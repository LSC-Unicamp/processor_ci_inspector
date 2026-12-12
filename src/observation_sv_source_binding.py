"""Closed source association check for two measured Processor_CI simulation wrappers.

This checks source syntax and recorded preprocessing, not elaboration or live identity.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import re

from src.observation_binding_admission import SourceSelection


VERILATOR_SHA256 = "d74a5f9cbe9665135fcdcfe2415894e26951d98eb5f01621c38955e6845003d9"
WRAPPER_ROOT = "/home/gabcro/Code/Processor_CI/wrappers"


@dataclass(frozen=True)
class Profile:
    config_sha256: str
    core_sha256: str
    wrapper_sha256: str
    top: str
    port: str
    core_file: str
    wrapper_file: str
    defines: tuple[str, ...]
    preprocessed_sha256: str
    preprocessed_size: int


PROFILES = {
    "ibex": Profile("4bd90ca5fcb2b824fa41ce89616d113f8dcf261daa4e0c873edca06c55b12216",
                     "4ac2430fa4467bf9be66afc90465240c216f36d0158ec6d0f7064bb36d9a200e",
                     "ea5b567ae37fd6c74164b33161fdfcfe47992c5de89c4e2d610151b23ae7e88b",
                     "ibex_top", "instr_addr_o", "rtl/ibex_top.sv", "ibex.sv",
                     ("-DSIMULATION", "-DPIPELINED_WISHBONE"),
                     "062cd253999bb02c22846f24aa11b0777b1758693334e5a9ebc4968dca31e1e4", 6974),
    "picorv32": Profile("5d1ebde8a445dccafb619c42a8c10780b9bbcf96d79c13728da13091216d50d1",
                        "0836050971b3c6cdd28ac3b1e5719a67fb645161912bef1e472e63995ceb0622",
                        "a65ce8b18ab0bfc84589ae9e6f52f7678566c2d45f6c423ca89ef5dc3f8d8bae",
                        "picorv32", "mem_addr", "picorv32.v", "picorv32.sv",
                        ("-DSIMULATION",),
                        "5e98f45963cd4950098b88990485d4470a076a417d5133f09380ec0135df7828", 4532),
}


@dataclass(frozen=True)
class PreprocessRecord:
    argv: tuple[str, ...]
    executable_sha256: str
    output_sha256: str
    output_size: int
    returncode: int
    stderr: bytes


@dataclass(frozen=True)
class SourceOutcome:
    selection: SourceSelection | None
    reason: str | None


def _fail(reason: str) -> SourceOutcome:
    return SourceOutcome(None, reason)


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _clean(text: str) -> str:
    # Comments and strings cannot manufacture a selected identifier.
    return re.sub(r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"',
                  lambda m: ' ' if not m.group().startswith('"') else '""', text)


def _balanced(text: str, opening: int) -> tuple[str, int] | None:
    depth = 0
    for pos in range(opening, len(text)):
        if text[pos] == '(':
            depth += 1
        elif text[pos] == ')':
            depth -= 1
            if depth == 0:
                return text[opening + 1:pos], pos + 1
    return None


def _module(text: str, name: str) -> tuple[str, str] | None:
    matches = list(re.finditer(r'\bmodule\s+' + re.escape(name) + r'\b', text))
    if len(matches) != 1:
        return None
    start = matches[0].end()
    # Ibex has an import statement before its parameter and port lists.
    imported = re.match(r"\s+import\s+[^;]+;", text[start:])
    if imported:
        start += imported.end()
    # Locate the final parenthesized port list before the declaration semicolon.
    semi = text.find(';', start)
    if semi < 0:
        return None
    header = text[start:semi]
    opens = [m.start() for m in re.finditer(r'\(', header)]
    if not opens:
        return None
    for offset in opens:
        parsed = _balanced(header, offset)
        if parsed and not header[parsed[1]:].strip():
            end = text.find('endmodule', semi)
            return (parsed[0], text[semi + 1:end]) if end >= 0 else None
    return None


def _port_check(header: str, port: str) -> str | None:
    entries = [part.strip() for part in header.split(',')]
    matched = [part for part in entries if re.search(r'\b' + re.escape(port) + r'\b', part)]
    if len(matched) != 1:
        return "port_declaration_count"
    entry = matched[0]
    if not re.fullmatch(r'output\s+(?:(?:logic|reg|wire)\s+)?\[\s*31\s*:\s*0\s*\]\s*' + re.escape(port), entry):
        return "port_width_or_direction"
    return None


def inspect_selected_text(case: str, core_text: str, selected_text: str) -> SourceOutcome:
    """Pure syntax check; callers must separately establish all byte and argv pins."""
    profile = PROFILES.get(case)
    if profile is None:
        return _fail("unsupported_profile")
    core = _module(_clean(core_text), profile.top)
    if core is None:
        return _fail("core_top_count")
    error = _port_check(core[0], profile.port)
    if error:
        return _fail("core_" + error)
    selected = _clean(selected_text)
    if re.search(r'`(?!line\b|timescale\b)', selected):
        return _fail("unresolved_preprocessor_branch")
    wrapper = _module(selected, "processorci_top")
    if wrapper is None:
        return _fail("wrapper_top_count")
    error = _port_check(wrapper[0], "core_addr")
    if error:
        return _fail("wrapper_" + error)
    body = wrapper[1]
    # A second declaration, continuous/procedural assignment, or other named
    # port connection to core_addr could add a driver or alias the signal.
    if re.search(r'\b(?:logic|wire|reg)\s*(?:\[[^]]+\]\s*)?core_addr\b', body):
        return _fail("duplicate_core_addr_declaration")
    if re.search(r'\b(?:assign\s+)?core_addr(?:\s*\[[^]]+\])?\s*(?:<=|=(?!=))', body):
        return _fail("extra_core_addr_driver")
    instances = list(re.finditer(r'\b' + re.escape(profile.top) + r'\s+Processor\s*\(', body))
    all_processor_instances = list(re.finditer(r'\b[A-Za-z_]\w*\s+Processor\s*\(', body))
    if len(instances) != 1 or len(all_processor_instances) != 1:
        return _fail("processor_instance_count")
    parsed = _balanced(body, instances[0].end() - 1)
    if parsed is None or not re.match(r'\s*;', body[parsed[1]:]):
        return _fail("unsupported_instance_syntax")
    connections = parsed[0]
    named = list(re.finditer(r'\.([A-Za-z_]\w*)\s*\(([^()]*)\)', connections))
    if len(named) != connections.count('.'):
        return _fail("unsupported_port_syntax")
    selected_ports = [m.group(2).strip() for m in named if m.group(1) == profile.port]
    if len(selected_ports) != 1:
        return _fail("selected_port_count")
    if selected_ports[0] != "core_addr":
        return _fail("wrong_association_target")
    if sum(m.group(2).strip() == "core_addr" for m in named) != 1:
        return _fail("conflicting_core_addr_association")
    if len(re.findall(r"\bcore_addr\b", selected)) != 2:
        return _fail("extra_core_addr_reference")
    return SourceOutcome(SourceSelection(f"Processor.{profile.port}", profile.core_sha256,
                                         profile.wrapper_sha256, "processorci_top.Processor",
                                         profile.port, None, 32), None)


def extract_source_selection(case: str, core: bytes, wrapper: bytes, config: bytes,
                             preprocessed: bytes, record: PreprocessRecord,
                             *, core_pin: str, wrapper_pin: str, config_pin: str) -> SourceOutcome:
    """Accept only the two recorded, exact source/preprocessing combinations."""
    profile = PROFILES.get(case)
    if profile is None:
        return _fail("unsupported_profile")
    if any(type(x) is not bytes for x in (core, wrapper, config, preprocessed)):
        return _fail("invalid_source_bytes")
    for label, value, supplied, fixed in (("core", core, core_pin, profile.core_sha256),
                                           ("wrapper", wrapper, wrapper_pin, profile.wrapper_sha256),
                                           ("config", config, config_pin, profile.config_sha256)):
        if supplied != fixed or _sha(value) != supplied:
            return _fail(label + "_digest_mismatch")
    try:
        cfg = json.loads(config)
    except (ValueError, UnicodeDecodeError):
        return _fail("config_unreadable")
    files = cfg.get("sim_files", cfg.get("files", []))
    flags = cfg.get("simulation_extra_flags", [])
    if (cfg.get("top_module") != profile.top or profile.core_file not in files
            or (case == "ibex" and "-DPIPELINED_WISHBONE" not in flags)):
        return _fail("config_selection_mismatch")
    argv = ("/usr/bin/verilator", "-E", *profile.defines,
            f"{WRAPPER_ROOT}/{profile.wrapper_file}")
    if (type(record) is not PreprocessRecord or record.argv != argv
            or record.executable_sha256 != VERILATOR_SHA256
            or record.returncode != 0 or record.stderr != b""):
        return _fail("preprocess_argv_or_tool_mismatch")
    if (record.output_sha256 != _sha(preprocessed) or record.output_size != len(preprocessed)
            or record.output_sha256 != profile.preprocessed_sha256
            or record.output_size != profile.preprocessed_size):
        return _fail("preprocess_output_mismatch")
    try:
        text = preprocessed.decode("utf-8")
        core_text = core.decode("utf-8")
    except UnicodeDecodeError:
        return _fail("source_encoding_unsupported")
    markers = re.findall(r'^`line\s+\d+\s+"([^"]+)"\s+\d+\s*$', text, re.M)
    if not markers or set(markers) != {argv[-1]}:
        return _fail("preprocess_origin_unsupported")
    return inspect_selected_text(case, core_text, text)
