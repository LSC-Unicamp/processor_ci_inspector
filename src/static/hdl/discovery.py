"""Conservative original and simulation HDL identification."""

from __future__ import annotations

import re
from hashlib import sha256
from pathlib import Path
from typing import TYPE_CHECKING, Any

if __package__:
    from .frameworks import recognize_frameworks
else:
    from hdl_frameworks import recognize_frameworks

if TYPE_CHECKING:
    from ...input.neutral_input import InspectorInputs


_EXTENSIONS = {".v": "Verilog", ".sv": "SystemVerilog",
               ".svh": "SystemVerilog",
               ".vhd": "VHDL", ".vhdl": "VHDL"}
_OVERRIDES = {"verilog": "Verilog", "systemverilog": "SystemVerilog",
              "vhdl": "VHDL"}
_VERILOG_TOP = re.compile(r"\bmodule\s+(?:automatic\s+)?([a-zA-Z_][\w$]*)\b")
_VHDL_TOP = re.compile(r"\bentity\s+([a-zA-Z][\w]*)\s+is\b", re.IGNORECASE)
_MAX_SOURCE_BYTES = 4 * 1024 * 1024
_FRAMEWORK_SUFFIXES = {".scala", ".py", ".bsv", ".bs"}
_NON_COMPILATION_HEADERS = {".h", ".vh"}
_SV_SYNTAX = (
    ("always", re.compile(r"\balways_(?:ff|comb|latch)\b")),
    ("logic", re.compile(r"(?m)^[ \t]*logic\b|\b(?:input|output|inout|parameter|localparam)\s+logic\b")),
    ("package", re.compile(r"(?m)^[ \t]*package[ \t]+[a-zA-Z_]")),
    ("type", re.compile(r"(?m)^[ \t]*(?:typedef|enum|interface|modport|clocking)\b")),
    ("unique_or_priority", re.compile(r"\b(?:unique|priority)\s+(?:case|if)\b")),
)
_MAX_FRAMEWORK_SOURCES = 512
_MAX_FRAMEWORK_BYTES = 64 * 1024 * 1024
_MAX_EVIDENCE_PATHS = 8
_PINNED_COMMENT_DECODINGS = {
    "lib/gaisler/misc/charrom.vhd": (
        {"7f531012f5bc58215ba1c896b70add03defa93c30e9daca1070e9997789195b5",
         "86deb2f3ede3cf0e3fa19b317c9857794a92c1f4bae6ce15d7bed1607a67ef55"}, b"--"),
    "src/core/scr1_tapc.sv": (
        {"f350b38e89f974a750117769009d5409d1fefd7f304f6369256e262adbfea937"}, b"//"),
    "src/core/pipeline/scr1_pipe_hdu.sv": (
        {"a351ff7e50b9cf2d42887338ff779fcc044d28b5062ce9ba9c70ddf4f2d0b5e6"}, b"//"),
    "mriscvcore/IRQ/IRQ.v": (
        {"94971fe6628aa5e8ff6f8ad7894deee35f837ac768f9978ff5cc47ed3007d136"}, b"//"),
}


def _code_only(text: str, *, vhdl: bool) -> str:
    """Mask comments and string literals without moving token positions."""
    output = list(text)
    index = 0
    state = "code"
    while index < len(text):
        char = text[index]
        next_char = text[index + 1] if index + 1 < len(text) else ""
        if state == "code":
            if char == '"':
                state = "string"
            elif char == "/" and next_char == "/":
                state = "line"
            elif char == "/" and next_char == "*":
                state = "block"
            elif vhdl and char == "-" and next_char == "-":
                state = "vhdl_line"
            else:
                index += 1
                continue
        elif state == "string" and char == "\\" and next_char:
            output[index] = output[index + 1] = " "
            index += 2
            continue
        elif state == "string" and char == '"':
            output[index] = " "
            state = "code"
            index += 1
            continue
        elif state in {"line", "vhdl_line"} and char == "\n":
            state = "code"
            index += 1
            continue
        elif state == "block" and char == "*" and next_char == "/":
            output[index] = output[index + 1] = " "
            state = "code"
            index += 2
            continue
        output[index] = "\n" if char == "\n" else " "
        index += 1
    return "".join(output)


def _language(path: str, overrides: dict[str, str]) -> str | None:
    if path in overrides:
        return _OVERRIDES[overrides[path]]
    return _EXTENSIONS.get(Path(path).suffix.lower())


def _decode_comment_only_bytes(content: bytes, *, vhdl: bool) -> str | None:
    """Permit damaged comment text while retaining strict source-code decoding."""
    masked = bytearray(content)
    state = "code"
    index = 0
    while index < len(content):
        char = content[index]
        next_char = content[index + 1] if index + 1 < len(content) else None
        if state == "code":
            if char == 34:
                state = "string"
            elif char == 47 and next_char == 47:
                state = "line"
                index += 2
                continue
            elif char == 47 and next_char == 42:
                state = "block"
                index += 2
                continue
            elif vhdl and char == 45 and next_char == 45:
                state = "line"
                index += 2
                continue
        elif state == "string":
            if char == 92 and next_char is not None:
                index += 2
                continue
            if char == 34:
                state = "code"
        elif state == "line":
            if char == 10:
                state = "code"
            elif char >= 128:
                masked[index] = 32
        elif state == "block":
            if char == 42 and next_char == 47:
                index += 2
                state = "code"
                continue
            if char >= 128:
                masked[index] = 32
        index += 1
    try:
        return masked.decode("utf-8")
    except UnicodeDecodeError:
        return None


def _read_source(root: Path, path: str, limit: int = _MAX_SOURCE_BYTES) -> tuple[str | None, str | None]:
    try:
        source = (root / path).resolve(strict=True)
        if not source.is_relative_to(root):
            return None, "source_outside_root"
        if not source.is_file():
            return None, "source_not_regular_file"
        if source.stat().st_size > limit:
            return None, "source_byte_limit"
        with source.open("rb") as handle:
            content = handle.read(limit + 1)
        if len(content) > limit:
            return None, "source_byte_limit"
        try:
            return content.decode("utf-8"), None
        except UnicodeDecodeError:
            # Existing exact-byte exceptions retain their hash gate. Other
            # sources may recover only bytes confined to comments.
            profile = _PINNED_COMMENT_DECODINGS.get(path)
            if profile is not None:
                if sha256(content).hexdigest() not in profile[0]:
                    return None, "source_unreadable"
                lines = content.splitlines(keepends=True)
                if not all(profile[1] in line[:next(i for i, value in enumerate(line)
                                                     if value >= 128)]
                           for line in lines if any(value >= 128 for value in line)):
                    return None, "source_unreadable"
                return content.translate(bytes(range(128)) + b" " * 128).decode("utf-8"), None
            comment_only = _decode_comment_only_bytes(
                content, vhdl=source.suffix.lower() in {".vhd", ".vhdl"})
            if comment_only is not None:
                return comment_only, None
            return None, "source_unreadable"
    except FileNotFoundError:
        return None, "source_missing"
    except (OSError, UnicodeError):
        return None, "source_unreadable"


def discover_direct_hdl(inputs: InspectorInputs, source_root: str | Path) -> dict[str, Any]:
    """Identify the original HDL and retain separate simulation languages."""
    return discover_source_hdl(
        source_root, top=inputs.raw["top"], sources=inputs.simulation_sources,
        overrides=inputs.language_overrides,
        original_sources=inputs.original_sources, generated=inputs.generated,
    )


def _find_top(
    root: Path, top: str | None, source_languages: list[tuple[str, str | None]],
) -> tuple[list[tuple[str, str]], str | None]:
    if top is None:
        return [], "top_unresolved"
    declarations: list[tuple[str, str]] = []
    for path, language in source_languages:
        if language is None:
            if Path(path).suffix.lower() in _NON_COMPILATION_HEADERS:
                continue
            return [], "unsupported_simulation_source_language"
        text, error = _read_source(root, path)
        if text is None:
            return [], error
        code = _code_only(text, vhdl=language == "VHDL")
        parser = _VHDL_TOP if language == "VHDL" else _VERILOG_TOP
        for declaration in parser.finditer(code):
            name = declaration.group(1)
            if (name.casefold() if language == "VHDL" else name) == (
                top.casefold() if language == "VHDL" else top
            ):
                declarations.append((path, language))
    if not declarations:
        return [], "top_absent"
    return declarations, "top_ambiguous" if len(declarations) > 1 else None


def _direct_source_set_dialect(
    root: Path, sources: list[tuple[str, str | None]],
) -> tuple[str | None, dict[str, Any], dict[str, str]]:
    """Classify the selected authored source text without preprocessing it."""
    dialects: dict[str, str] = {}
    evidence: dict[str, Any] = {
        "method": "configured_source_syntax", "preprocessor_evaluated": False,
        "source_count": len(sources),
    }
    decisive: dict[str, Any] | None = None
    for path, language in sources:
        if language is None and Path(path).suffix.lower() in _NON_COMPILATION_HEADERS:
            continue
        if language not in {"Verilog", "SystemVerilog", "VHDL"}:
            evidence.update(reason="unsupported_source_language", path=path)
            return None, evidence, {}
        text, error = _read_source(root, path)
        if error is not None:
            evidence.update(reason=error, path=path)
            return None, evidence, {}
        dialect = language
        feature = "configured_language"
        line = None
        if language == "Verilog":
            code = _code_only(text, vhdl=False)
            matches = [(match.start(), name) for name, pattern in _SV_SYNTAX
                       if (match := pattern.search(code)) is not None]
            if matches:
                position, feature = min(matches)
                line = code.count("\n", 0, position) + 1
                dialect = "SystemVerilog"
        dialects[path] = dialect
        if dialect == "SystemVerilog" and decisive is None:
            decisive = {"path": path, "feature": feature}
            if line is not None:
                decisive["line"] = line
        elif decisive is None and language == "VHDL":
            decisive = {"path": path, "feature": feature}
    found = set(dialects.values())
    if not found:
        evidence["reason"] = "no_compilation_units"
        return None, evidence, dialects
    if "VHDL" in found and len(found) > 1:
        evidence["reason"] = "incompatible_source_dialects"
        return None, evidence, dialects
    result = ("SystemVerilog" if "SystemVerilog" in found else
              "VHDL" if "VHDL" in found else "Verilog")
    if decisive is None:
        decisive = {"path": next(iter(dialects)), "feature": "verilog_source_set"}
    evidence.update(decisive)
    return result, evidence, dialects


def _framework_evidence(
    root: Path, originals: list[str],
) -> tuple[dict[str, list[str]], dict[str, str]]:
    paths = [path for path in originals if Path(path).suffix.lower() in _FRAMEWORK_SUFFIXES]
    candidates: dict[str, list[str]] = {}
    errors: dict[str, str] = {}
    remaining = _MAX_FRAMEWORK_BYTES
    if len(paths) > _MAX_FRAMEWORK_SOURCES:
        errors[paths[_MAX_FRAMEWORK_SOURCES]] = "framework_source_limit"
    for path in paths[:_MAX_FRAMEWORK_SOURCES]:
        if remaining <= 0:
            errors[path] = "framework_byte_limit"
            break
        text, error = _read_source(root, path, min(remaining, _MAX_SOURCE_BYTES))
        if error is not None:
            errors[path] = error
            continue
        remaining -= len(text.encode("utf-8"))
        for framework in sorted(recognize_frameworks(path, text)):
            candidates.setdefault(framework, []).append(path)
    return candidates, errors


def discover_source_hdl(
    source_root: str | Path, *, top: str | None, sources: list[str],
    overrides: dict[str, str], original_sources: list[str] | None, generated: bool,
) -> dict[str, Any]:
    simulation = [(path, _language(path, overrides)) for path in sources]
    evidence: dict[str, Any] = {"top": top, "paths": []}
    result: dict[str, Any] = {
        "main_hdl": None, "hdl_status": "unresolved", "other_hdls": [],
        "top_file_language": None, "top_file_compile_dialect": None,
        "source_set_compile_dialect": None, "source_set_dialect_evidence": {},
        "simulation_hdls": list(dict.fromkeys(language for _, language in simulation if language)),
        "generated_rtl": True if generated else None, "hdl_evidence": evidence,
    }
    root = Path(source_root).resolve()
    originals = sorted(set(original_sources or []))
    conventional = [(path, language) for path in originals
                    if (language := _language(path, overrides))]
    direct_sources = conventional if originals else simulation
    original_languages = list(dict.fromkeys(
        language for _, language in (conventional if originals
                                    else ([] if generated else simulation)) if language
    ))
    frameworks, errors = _framework_evidence(root, originals)
    original_languages.extend(framework for framework in sorted(frameworks)
                              if framework not in original_languages)
    # A preparation step can generate simulation artifacts while the selected
    # processor top still belongs to an explicitly listed authored RTL set.
    # Resolve that top from originals; generated output is never substituted.
    declarations, reason = (_find_top(root, top, direct_sources)
                            if not generated or conventional else ([], None))

    if errors:
        evidence["original_source_errors"] = dict(list(errors.items())[:_MAX_EVIDENCE_PATHS])
        evidence["original_source_error_count"] = len(errors)
    if frameworks:
        evidence["framework_candidates"] = {
            framework: paths[:_MAX_EVIDENCE_PATHS] for framework, paths in sorted(frameworks.items())
        }
    if len(frameworks) > 1 or (frameworks and declarations):
        result["hdl_status"] = "ambiguous"
        evidence["reason"] = "competing_original_hdl_evidence"
    elif frameworks and not errors:
        framework, paths = next(iter(frameworks.items()))
        result.update(main_hdl=framework, hdl_status="detected", generated_rtl=True)
        evidence.update(method="original_source_framework", source_role="authored_original",
                        paths=paths[:_MAX_EVIDENCE_PATHS])
    elif errors:
        evidence["reason"] = "original_source_analysis_incomplete"
    elif len(declarations) == 1:
        path, language = declarations[0]
        result.update(main_hdl=language, hdl_status="detected", generated_rtl=bool(generated))
        result["top_file_language"] = language
        evidence.update(paths=[path], method="top_declaration",
                        source_role="authored_original" if originals else "simulation_direct_rtl")
        if not generated:
            dialect, dialect_evidence, path_dialects = _direct_source_set_dialect(
                root, direct_sources)
            dialect_evidence["source_role"] = (
                "authored_original" if originals else "simulation_direct_rtl")
            result["source_set_compile_dialect"] = dialect
            result["source_set_dialect_evidence"] = dialect_evidence
            result["top_file_compile_dialect"] = path_dialects.get(path)
            if dialect is None:
                result.update(main_hdl=None, hdl_status="unresolved")
                evidence["reason"] = "source_set_dialect_unresolved"
            else:
                # A direct RTL design compiles the configured set, even when
                # the top file itself has a narrower Verilog suffix.
                result["main_hdl"] = dialect
    elif (generated and not declarations) or (originals and not conventional):
        if original_sources is None:
            evidence["reason"] = "original_sources_absent"
        elif not original_sources:
            evidence["reason"] = "original_sources_empty"
        else:
            evidence["reason"] = "original_framework_unrecognized"
    else:
        evidence.update(paths=[path for path, _ in declarations], reason=reason)
    result["other_hdls"] = [language for language in original_languages
                             if language != result["main_hdl"]]
    return result
