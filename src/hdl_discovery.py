"""Conservative HDL identification for a resolved direct-RTL Inspector job."""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .neutral_input import InspectorInputs


_EXTENSIONS = {".v": "Verilog", ".sv": "SystemVerilog",
               ".vhd": "VHDL", ".vhdl": "VHDL"}
_OVERRIDES = {"verilog": "Verilog", "systemverilog": "SystemVerilog",
              "vhdl": "VHDL"}
_VERILOG_TOP = re.compile(r"\bmodule\s+(?:automatic\s+)?([a-zA-Z_][\w$]*)\b")
_VHDL_TOP = re.compile(r"\bentity\s+([a-zA-Z][\w]*)\s+is\b", re.IGNORECASE)
_MAX_SOURCE_BYTES = 4 * 1024 * 1024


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


def discover_direct_hdl(inputs: InspectorInputs, source_root: str | Path) -> dict[str, Any]:
    """Return a main HDL only when one selected source declares the top.

    Authored generator sources require a separate framework analysis. Missing,
    oversized, unreadable or multiply declared tops remain unresolved.
    """
    return discover_source_hdl(
        source_root, top=inputs.raw["top"], sources=inputs.simulation_sources,
        overrides=inputs.language_overrides,
        generated=inputs.generated or bool(inputs.original_sources),
    )


def discover_source_hdl(
    source_root: str | Path, *, top: str | None, sources: list[str],
    overrides: dict[str, str], generated: bool,
) -> dict[str, Any]:
    source_languages = [(path, _language(path, overrides)) for path in sources]
    result: dict[str, Any] = {"main_hdl": None, "hdl_status": "unresolved",
                              "other_hdls": [], "simulation_hdls": list(dict.fromkeys(
                                  language for _, language in source_languages if language)),
                              "hdl_evidence": {"top": top, "paths": []}}
    if generated:
        result["hdl_evidence"]["reason"] = "authored_source_framework_analysis_pending"
        return result
    if top is None:
        result["hdl_evidence"]["reason"] = "top_unresolved"
        return result
    declarations: list[tuple[str, str]] = []
    root = Path(source_root).resolve()
    for path, language in source_languages:
        if language is None:
            result["hdl_evidence"]["reason"] = "unsupported_simulation_source_language"
            return result
        try:
            source = (root / path).resolve(strict=True)
            size = source.stat().st_size
        except OSError:
            result["hdl_evidence"]["reason"] = "source_unavailable_or_outside_root"
            return result
        if not source.is_relative_to(root) or size > _MAX_SOURCE_BYTES:
            result["hdl_evidence"]["reason"] = "source_unavailable_or_outside_root"
            return result
        try:
            text = source.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            result["hdl_evidence"]["reason"] = "source_unreadable"
            return result
        code = _code_only(text, vhdl=language == "VHDL")
        parser = _VHDL_TOP if language == "VHDL" else _VERILOG_TOP
        for declaration in parser.finditer(code):
            name = declaration.group(1)
            if (name.casefold() if language == "VHDL" else name) == (
                top.casefold() if language == "VHDL" else top
            ):
                declarations.append((path, language))
    if len(declarations) == 1:
        path, language = declarations[0]
        result["main_hdl"] = language
        result["hdl_status"] = "detected"
        result["hdl_evidence"].update(paths=[path], method="top_declaration",
                                      source_role="simulation_direct_rtl")
    else:
        result["hdl_evidence"].update(
            paths=[path for path, _ in declarations],
            reason="top_absent" if not declarations else "top_ambiguous",
        )
    return result
