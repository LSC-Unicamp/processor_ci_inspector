"""Bounded GHW/ghwdump adapter for the measured eight-bit GHDL subset.

The caller verifies the source Binding. The captured run argv is the sole
physical-time authority; ghwdump's ``fs`` suffix is deliberately ignored.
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


CONVERTER = Path("/usr/bin/ghwdump")
CONVERTER_SHA256 = "e2002e306735e33cff4826e0bb8178ea2c39bac51db6706e6d58c0a4f3cf0206"
MAX_SOURCE = 4096
MAX_GHW = 4096
MAX_HIERARCHY = 8192
MAX_TIMED = 16384
MAX_CONVERTER = 1000000
TIMEOUT_SECONDS = 5
_DIGEST = re.compile(r"[0-9a-f]{64}\Z")
_DECL = re.compile(r"(port-in|port-out|signal) (/[^: ]+): ([a-z_]+(?: \(7 downto 0\))?): #(\d+)(?:-#(\d+))?")
_VALUE = re.compile(r"#(\d+): '([UX01ZWLH-])' \((\d+)\)")
_CODES = {"U": 0, "X": 1, "0": 2, "1": 3, "Z": 4, "W": 5, "L": 6, "H": 7, "-": 8}


@dataclass(frozen=True)
class ReaderResult:
    candidate: Candidate | None
    reason: str | None


class ParseError(ValueError):
    pass


def _fail(reason: str) -> ReaderResult:
    return ReaderResult(None, reason)


def _bounded_hash(path: Path, limit: int) -> str:
    if path.stat().st_size > limit:
        raise ParseError("input_size_limit")
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ParseError("input_size_limit")
    return hashlib.sha256(data).hexdigest()


def _unit(argv: tuple[str, ...]) -> str | None:
    if not argv or Path(argv[0]).name != "ghdl" or argv.count("-r") != 1:
        return "invalid_run_argv"
    captures = [arg for arg in argv if arg.startswith("--wave=")]
    if len(captures) != 1 or not captures[0].endswith(".ghw"):
        return "invalid_run_argv"
    flags = [arg for arg in argv if arg.startswith("--time-resolution")]
    if not flags:
        return "time_unit_absent"
    if len(flags) != 1 or flags[0] != "--time-resolution=ps":
        return "time_unit_conflict"
    return None


def _binding(request: Request, binding: Binding) -> str | None:
    if (not binding.source_verified or binding.source_digest != request.source_digest
            or binding.logical_path != request.logical_path or not binding.live_path
            or not binding.waveform_path):
        return "unverified_binding"
    if request.width != 8 or binding.width != 8:
        return "width_mismatch"
    if request.index != binding.index:
        return "index_mismatch"
    if request.time_ps < 0:
        return "time_mismatch"
    path = binding.waveform_path
    if not path.startswith("/") or not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", path.rsplit("/", 1)[-1]):
        return "unsupported_path"
    name = path.rsplit("/", 1)[-1]
    if request.index is None:
        if not binding.logical_path.endswith(f".{name}") or not binding.live_path.endswith(f".{name}"):
            return "unverified_binding"
    elif (request.index not in (0, 1)
          or not binding.logical_path.endswith(f".{name}[{request.index}]")
          or not binding.live_path.endswith(f".{name}[{request.index}]")):
        return "index_mismatch"
    if len(binding.waveform_element_ids) != 8 or len(set(binding.waveform_element_ids)) != 8:
        return "ambiguous_element_ids"
    if not all(re.fullmatch(r"#\d+", item) for item in binding.waveform_element_ids):
        return "ambiguous_element_ids"
    return None


def _lines(data: bytes, limit: int) -> list[str]:
    if len(data) > limit:
        raise ParseError("output_size_limit")
    try:
        text = data.decode("ascii")
    except UnicodeDecodeError as exc:
        raise ParseError("malformed_output") from exc
    if not text.endswith("\n"):
        raise ParseError("truncated_output")
    return text.splitlines()


def _declarations(lines: list[str], *, types: bool) -> dict[str, tuple[str, str, tuple[str, ...]]]:
    if types:
        required = (
            "type std_ulogic_vector is array (natural range <>) of std_ulogic;",
            "type word_array is array (integer range <>) of std_ulogic_vector (7 downto 0);",
            "subtype word_array is word_array (0 to 1);",
        )
        if any(lines.count(item) != 1 for item in required):
            raise ParseError("type_or_range_mismatch")
    paths: dict[str, tuple[str, str, tuple[str, ...]]] = {}
    for line in lines:
        if not line.startswith(("signal ", "port-in ", "port-out ")):
            continue
        match = _DECL.fullmatch(line)
        if match is None:
            raise ParseError("malformed_hierarchy")
        kind, path, type_name, start, end = match.groups()
        if path in paths:
            raise ParseError("duplicate_path")
        first = int(start)
        last = int(end or start)
        if last < first or last - first > 64:
            raise ParseError("element_span_mismatch")
        paths[path] = (kind, type_name, tuple(f"#{i}" for i in range(first, last + 1)))
    return paths


def parse_listings(hierarchy: bytes, timed: bytes, request: Request,
                   binding: Binding, run_argv: tuple[str, ...]) -> ReaderResult:
    """Return one exact-tick settled value, or an explicit unresolved reason."""
    reason = _binding(request, binding) or _unit(run_argv)
    if reason:
        return _fail(reason)
    try:
        hlines = _lines(hierarchy, MAX_HIERARCHY)
        tlines = _lines(timed, MAX_TIMED)
        hpaths = _declarations(hlines, types=True)
        first_time = next((i for i, line in enumerate(tlines) if line.startswith("Time is ")), None)
        if first_time is None:
            raise ParseError("truncated_output")
        tpaths = _declarations(tlines[:first_time], types=False)
        path = binding.waveform_path
        if path not in hpaths or path not in tpaths:
            raise ParseError("missing_path")
        if hpaths[path] != tpaths[path]:
            raise ParseError("hierarchy_conflict")
        kind, type_name, full_ids = hpaths[path]
        if kind != "signal" and (request.index is not None or kind not in ("port-in", "port-out")):
            raise ParseError("signal_type_mismatch")
        expected_type = "word_array" if request.index is not None else "std_ulogic_vector (7 downto 0)"
        if type_name != expected_type:
            raise ParseError("signal_type_mismatch")
        if len(full_ids) != (16 if request.index is not None else 8):
            raise ParseError("element_span_mismatch")
        offset = 8 * (request.index or 0)
        selected_ids = full_ids[offset:offset + 8]
        if selected_ids != binding.waveform_element_ids:
            raise ParseError("identifier_mismatch")
        # Port sharing is permitted, but two distinct signal declarations may
        # not claim a selected bit. It would make the signal identity ambiguous.
        for other_path, (other_kind, _, ids) in hpaths.items():
            if other_path != path and other_kind == "signal" and set(ids) & set(selected_ids):
                raise ParseError("ambiguous_element_ids")
        target_sections: list[dict[str, str]] = []
        tick: int | None = None
        values: dict[str, str] = {}
        previous_tick: int | None = None
        for line in tlines[first_time:]:
            if line.startswith("Time is "):
                match = re.fullmatch(r"Time is (\d+) fs", line)
                if match is None:
                    raise ParseError("malformed_time")
                if tick == request.time_ps:
                    target_sections.append(values)
                tick = int(match.group(1))
                if previous_tick is not None and tick < previous_tick:
                    raise ParseError("malformed_time")
                previous_tick = tick
                values = {}
            elif line.startswith("#"):
                match = _VALUE.fullmatch(line)
                if match is None or tick is None:
                    raise ParseError("malformed_value")
                number, bit, code = match.groups()
                if _CODES[bit] != int(code):
                    raise ParseError("malformed_logic_state")
                identifier = f"#{number}"
                if identifier in values:
                    raise ParseError("duplicate_selected_id" if identifier in selected_ids else "malformed_value")
                values[identifier] = bit
            else:
                raise ParseError("malformed_output")
        if tick == request.time_ps:
            target_sections.append(values)
        if len(target_sections) > 1:
            raise ParseError("duplicate_requested_time")
        if not target_sections:
            raise ParseError("missing_time")
        section = target_sections[0]
        if any(identifier not in section for identifier in selected_ids):
            raise ParseError("missing_value")
        bits = "".join(section[identifier] for identifier in selected_ids)
        return ReaderResult(Candidate(
            "waveform", request.source_digest, path, request.time_ps,
            "settled-at-timestamp", request.index, 8, bits,
            phase_verified=True, element_ids=selected_ids,
            time_unit_ps_proofs=(1,), time_ticks=request.time_ps), None)
    except ParseError as exc:
        return _fail(str(exc))


def _convert(path: Path, flags: tuple[str, ...], limit: int) -> bytes:
    with tempfile.TemporaryFile() as output:
        def bound_output() -> None:
            resource.setrlimit(resource.RLIMIT_FSIZE, (limit, limit))
        run = subprocess.run((str(CONVERTER), *flags, str(path)), stdout=output,
                             stderr=subprocess.DEVNULL, timeout=TIMEOUT_SECONDS,
                             check=False, preexec_fn=bound_output)
        if run.returncode == -signal.SIGXFSZ or output.tell() >= limit:
            raise ParseError("output_size_limit")
        if run.returncode:
            raise ParseError("converter_failed")
        output.seek(0)
        return output.read(limit + 1)


def read_observation(request: Request, binding: Binding, source_file: Path,
                     ghw_file: Path, expected_source_hash: str,
                     expected_ghw_hash: str, expected_hierarchy_hash: str,
                     expected_timed_hash: str,
                     run_argv: tuple[str, ...]) -> ReaderResult:
    """Rehash bounded inputs and both converter outputs before parsing."""
    reason = _binding(request, binding) or _unit(run_argv)
    if reason:
        return _fail(reason)
    pins = (expected_source_hash, expected_ghw_hash, expected_hierarchy_hash, expected_timed_hash)
    if any(_DIGEST.fullmatch(item) is None for item in pins) or expected_source_hash != request.source_digest:
        return _fail("invalid_pin")
    try:
        if _bounded_hash(Path(source_file), MAX_SOURCE) != expected_source_hash:
            return _fail("source_hash_mismatch")
        if _bounded_hash(Path(ghw_file), MAX_GHW) != expected_ghw_hash:
            return _fail("ghw_hash_mismatch")
        if _bounded_hash(CONVERTER, MAX_CONVERTER) != CONVERTER_SHA256:
            return _fail("unsupported_converter")
        hierarchy = _convert(Path(ghw_file), ("-H", "-t"), MAX_HIERARCHY)
        timed = _convert(Path(ghw_file), ("-H", "-T", "-s"), MAX_TIMED)
        if hashlib.sha256(hierarchy).hexdigest() != expected_hierarchy_hash:
            return _fail("hierarchy_hash_mismatch")
        if hashlib.sha256(timed).hexdigest() != expected_timed_hash:
            return _fail("timed_hash_mismatch")
        return parse_listings(hierarchy, timed, request, binding, run_argv)
    except FileNotFoundError:
        return _fail("unsupported_converter")
    except subprocess.TimeoutExpired:
        return _fail("converter_timeout")
    except ParseError as exc:
        return _fail(str(exc))
    except OSError:
        return _fail("input_or_converter_error")
