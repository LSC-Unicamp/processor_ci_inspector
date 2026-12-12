"""Bounded FST-to-VCD adapter for the measured M2 parity subsets.

The caller remains responsible for verifying the source-to-logical Binding.
Only the trace declaration and events are established here.
"""

from dataclasses import dataclass
import hashlib
from pathlib import Path
import re
import resource
import signal
import subprocess
import tempfile

from src.observation_contract import Binding, Candidate, Request


CONVERTER_SHA256 = "727e1d46c9e0163a2e9fe393dfaab5b73f13915d98d433ffbfc3456ba678c622"
CONVERTER = Path("/usr/bin/fst2vcd")
MAX_SOURCE = 4096
MAX_FST = 4096
MAX_VCD = 16384
PICO_SOURCE_SHA256 = "0836050971b3c6cdd28ac3b1e5719a67fb645161912bef1e472e63995ceb0622"
PICO_FST_SHA256 = "3f2457504fd6777782cdfa0efe02828e5b8ae061ecc576c6a0d246f31d20fbe6"
PICO_VCD_SHA256 = "f5393f2708564d1a800b3a2454b95f57e71f8be3adf4d387b506f190dd03a6a0"
PICO_PUBLIC_FST_SHA256 = "df1267e11d629c9606a574caf90eafb4fc93a0e2e0f3b6663eb5cdcb835f4f2a"
PICO_PUBLIC_VCD_SHA256 = "ee122492516fe96a156b0cb1333d6b35b7dc038b5fa0de88428af8a57c497f6d"
PICO_CONVERSIONS = {
    PICO_FST_SHA256: PICO_VCD_SHA256,
    PICO_PUBLIC_FST_SHA256: PICO_PUBLIC_VCD_SHA256,
}
PICO_PATH = "processorci_top.Processor.mem_addr"
PICO_ID = "D"
PICO_MAX_SOURCE = 98304
PICO_MAX_FST = 8192
PICO_MAX_VCD = 32768
TIMEOUT_SECONDS = 5


@dataclass(frozen=True)
class ReaderResult:
    candidate: Candidate | None
    reason: str | None


class VcdError(ValueError):
    pass


def _fail(reason: str) -> ReaderResult:
    return ReaderResult(None, reason)


def _bounded_hash(path: Path, limit: int) -> str:
    if path.stat().st_size > limit:
        raise VcdError("input_size_limit")
    data = path.read_bytes()
    if len(data) > limit:
        raise VcdError("input_size_limit")
    return hashlib.sha256(data).hexdigest()


def _validate_binding(request: Request, binding: Binding) -> str | None:
    if (not binding.source_verified
            or binding.source_digest != request.source_digest
            or binding.logical_path != request.logical_path
            or not binding.live_path or not binding.waveform_path):
        return "unverified_binding"
    if not ((request.width == binding.width == 8) or
            (request.width == binding.width == 32 and
             request.source_digest == PICO_SOURCE_SHA256 and
             binding.waveform_path == binding.live_path == PICO_PATH and
             binding.waveform_element_ids == (PICO_ID,) and
             request.index is None)):
        return "width_mismatch"
    if request.time_ps < 0:
        return "time_mismatch"
    if request.index != binding.index:
        return "index_mismatch"
    if request.width == 8 and request.index is None:
        if re.search(r"\[-?\d+\](?:\[7:0\])?$", binding.waveform_path):
            return "index_mismatch"
    elif request.width == 8 and not binding.waveform_path.endswith((f"[{request.index}]",
                                             f"[{request.index}][7:0]")):
        return "index_mismatch"
    if len(binding.waveform_element_ids) != 1 or not binding.waveform_element_ids[0]:
        return "identifier_mismatch"
    return None


def parse_vcd(data: bytes, request: Request, binding: Binding) -> ReaderResult:
    """Parse only the small converted VCD subset; malformed data fails closed."""
    reason = _validate_binding(request, binding)
    if reason:
        return _fail(reason)
    pico = request.width == 32
    if len(data) > (PICO_MAX_VCD if pico else MAX_VCD):
        return _fail("output_size_limit")
    try:
        stream = data.decode("ascii")
    except UnicodeDecodeError:
        return _fail("malformed_vcd")
    tokens = stream.split()
    scopes: list[str] = []
    if not stream.endswith("\n"):
        return _fail("malformed_vcd")
    paths: dict[str, tuple[str, int, str, str]] = {}
    identifiers: set[str] = set()
    identifier_widths: dict[str, int] = {}
    timescales: list[str] = []
    mode: str | None = None
    pos = 0
    try:
        while pos < len(tokens):
            directive = tokens[pos]
            pos += 1
            if directive == "$enddefinitions":
                if tokens[pos] != "$end" or scopes:
                    raise VcdError("malformed_vcd")
                pos += 1
                break
            if directive not in ("$date", "$version", "$timescale", "$scope", "$upscope", "$var"):
                raise VcdError("malformed_vcd")
            end = tokens.index("$end", pos)
            args = tokens[pos:end]
            pos = end + 1
            if directive == "$timescale":
                timescales.append("".join(args))
            elif directive == "$scope":
                if len(args) != 2 or args[0] not in ("module", "sv_array", "vhdl_architecture"):
                    raise VcdError("malformed_vcd")
                scope_mode = "nvc" if args[0] == "vhdl_architecture" else "verilator"
                if mode is not None and mode != scope_mode:
                    raise VcdError("malformed_vcd")
                mode = scope_mode
                scopes.append(args[1])
            elif directive == "$upscope":
                if args or not scopes:
                    raise VcdError("malformed_vcd")
                scopes.pop()
            elif directive == "$var":
                kinds = ("wire", "logic", "parameter", "integer") if pico else ("wire", "logic")
                if len(args) not in (4, 5) or args[0] not in kinds or not scopes:
                    raise VcdError("malformed_vcd")
                kind, width_text, identifier, name = args[:4]
                bounds = args[4] if len(args) == 5 else ""
                if not width_text.isdecimal():
                    raise VcdError("malformed_vcd")
                if mode == "verilator" and identifier in identifiers and not pico:
                    raise VcdError("duplicate_identifier")
                identifiers.add(identifier)
                if identifier in identifier_widths and identifier_widths[identifier] != int(width_text):
                    raise VcdError("width_mismatch")
                identifier_widths[identifier] = int(width_text)
                path = ".".join((*scopes, name))
                if path in paths:
                    raise VcdError("duplicate_path")
                if pico:
                    width = int(width_text)
                    if mode != "verilator" or width < 1 or width > 128 or bounds != (
                            f"[{width - 1}:0]" if width > 1 or kind == "parameter" else ""):
                        raise VcdError("width_mismatch")
                elif mode == "nvc":
                    if bounds or (int(width_text) > 1 and not re.search(r"\[7:0\]$", name)):
                        raise VcdError("width_mismatch")
                elif int(width_text) > 1 and bounds != "[7:0]":
                    raise VcdError("width_mismatch")
                paths[path] = (identifier, int(width_text), bounds, kind)
        else:
            raise VcdError("malformed_vcd")
        if not timescales:
            raise VcdError("missing_timescale")
        if len(timescales) != 1 or timescales[0] != ("1fs" if mode == "nvc" else "1ps"):
            raise VcdError("conflicting_timescale")
        declaration = paths.get(binding.waveform_path)
        if declaration is None:
            raise VcdError("missing_path")
        identifier, width, bounds, kind = declaration
        if width != request.width or bounds != ("" if mode == "nvc" else f"[{width - 1}:0]") or kind not in ("logic", "wire"):
            raise VcdError("width_mismatch")
        if identifier != binding.waveform_element_ids[0]:
            raise VcdError("identifier_mismatch")
        if (mode == "nvc" or pico) and sum(row[0] == identifier for row in paths.values()) != 1:
            raise VcdError("duplicate_identifier")
        if request.index is not None and not binding.waveform_path.endswith(
                f"[{request.index}][7:0]" if mode == "nvc" else f"[{request.index}]"):
            raise VcdError("index_mismatch")
        target_tick = request.time_ps * (1000 if mode == "nvc" else 1)
        current_tick: int | None = None
        latest: str | None = None
        selected_events: set[int] = set()
        in_dumpvars = False
        while pos < len(tokens):
            token = tokens[pos]
            pos += 1
            if token.startswith("#"):
                if in_dumpvars or not token[1:].isdecimal():
                    raise VcdError("malformed_vcd")
                tick = int(token[1:])
                if current_tick is not None and tick <= current_tick:
                    raise VcdError("malformed_vcd")
                current_tick = tick
            elif token == "$dumpvars":
                if in_dumpvars or current_tick is None:
                    raise VcdError("malformed_vcd")
                in_dumpvars = True
            elif token == "$end":
                if not in_dumpvars:
                    raise VcdError("malformed_vcd")
                in_dumpvars = False
            elif token.startswith("b"):
                if current_tick is None or pos >= len(tokens):
                    raise VcdError("malformed_vcd")
                bits = token[1:]
                event_id = tokens[pos]
                pos += 1
                alphabet = "01U" if mode == "nvc" else "01"
                if event_id not in identifiers or not bits or any(bit not in alphabet for bit in bits):
                    raise VcdError("invalid_bits" if event_id in identifiers else "malformed_vcd")
                if (mode == "nvc" or pico) and len(bits) != identifier_widths[event_id]:
                    raise VcdError("width_mismatch")
                if event_id == identifier:
                    if len(bits) != request.width:
                        raise VcdError("width_mismatch")
                    if current_tick in selected_events:
                        raise VcdError("ambiguous_events")
                    selected_events.add(current_tick)
                    if current_tick <= target_tick:
                        latest = bits
            elif token and token[0] in ("01UXZWLH-" if mode == "nvc" else "01"):
                if current_tick is None or token[1:] not in identifiers or len(token) < 2:
                    raise VcdError("malformed_vcd")
                if mode == "nvc" and token[0] not in "01U":
                    raise VcdError("invalid_bits")
                if (mode == "nvc" or pico) and identifier_widths[token[1:]] != 1:
                    raise VcdError("width_mismatch")
                if token[1:] == identifier:
                    raise VcdError("width_mismatch")
            else:
                raise VcdError("malformed_vcd")
        if in_dumpvars:
            raise VcdError("malformed_vcd")
        if latest is None:
            return _fail("missing_value")
        return ReaderResult(Candidate(
            "waveform", request.source_digest, binding.waveform_path,
            request.time_ps, "settled-at-timestamp", request.index, request.width, latest,
            phase_verified=True, element_ids=(identifier,),
            time_unit_ps_proofs=(1,) if mode == "verilator" else (),
            time_ticks=target_tick,
            time_unit_fs_proofs=(1,) if mode == "nvc" else ()), None)
    except (VcdError, ValueError, IndexError) as exc:
        return _fail(str(exc) if isinstance(exc, VcdError) else "malformed_vcd")


def read_observation(request: Request, binding: Binding, source_file: Path,
                     fst_file: Path, expected_source_hash: str,
                     expected_fst_hash: str, expected_vcd_hash: str) -> ReaderResult:
    """Rehash files, verify the pinned converter, and return one settled candidate."""
    reason = _validate_binding(request, binding)
    if reason:
        return _fail(reason)
    if (not all(re.fullmatch(r"[0-9a-f]{64}", digest) for digest in
                (expected_source_hash, expected_fst_hash, expected_vcd_hash))
            or expected_source_hash != request.source_digest):
        return _fail("invalid_pin")
    if request.width == 32:
        if expected_fst_hash not in PICO_CONVERSIONS:
            return _fail("fst_hash_mismatch")
        if expected_vcd_hash != PICO_CONVERSIONS[expected_fst_hash]:
            return _fail("unsupported_conversion")
    source_limit, fst_limit, vcd_limit = ((PICO_MAX_SOURCE, PICO_MAX_FST, PICO_MAX_VCD)
                                           if request.width == 32 else
                                           (MAX_SOURCE, MAX_FST, MAX_VCD))
    try:
        if _bounded_hash(Path(source_file), source_limit) != expected_source_hash:
            return _fail("source_hash_mismatch")
        if _bounded_hash(Path(fst_file), fst_limit) != expected_fst_hash:
            return _fail("fst_hash_mismatch")
        if _bounded_hash(CONVERTER, 1000000) != CONVERTER_SHA256:
            return _fail("unsupported_converter")
        with tempfile.TemporaryFile() as output:
            def bound_output() -> None:
                resource.setrlimit(resource.RLIMIT_FSIZE, (vcd_limit, vcd_limit))
            run = subprocess.run((str(CONVERTER), str(fst_file)), stdout=output,
                                 stderr=subprocess.DEVNULL, timeout=TIMEOUT_SECONDS,
                                 check=False, preexec_fn=bound_output)
            if run.returncode == -signal.SIGXFSZ:
                return _fail("output_size_limit")
            if run.returncode:
                return _fail("converter_failed")
            if output.tell() > vcd_limit:
                return _fail("output_size_limit")
            output.seek(0)
            converted = output.read(vcd_limit + 1)
            if hashlib.sha256(converted).hexdigest() != expected_vcd_hash:
                return _fail("unsupported_conversion")
            return parse_vcd(converted, request, binding)
    except FileNotFoundError:
        return _fail("unsupported_converter")
    except subprocess.TimeoutExpired:
        return _fail("converter_timeout")
    except VcdError as exc:
        return _fail(str(exc))
    except OSError:
        return _fail("input_or_converter_error")
