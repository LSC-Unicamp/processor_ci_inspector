"""Small, fail-closed composition of the bounded readers and selection contract.

The caller supplies a source-verified Binding and, optionally, a separately
captured live Candidate. A caller's ``source_verified=True`` is an assertion,
not independent provenance proof; this API is not a general production binding
or live-capture mechanism.
"""

from dataclasses import dataclass
from pathlib import Path

from . import fst_reader as fst_observation_reader, ghw_reader as ghw_observation_reader
from .contract import Binding, Candidate, Request, Result, select_observation


@dataclass(frozen=True)
class FstCapture:
    source_file: Path
    fst_file: Path
    source_sha256: str
    fst_sha256: str
    vcd_sha256: str


@dataclass(frozen=True)
class GhwCapture:
    source_file: Path
    ghw_file: Path
    source_sha256: str
    ghw_sha256: str
    hierarchy_sha256: str
    timed_sha256: str
    run_argv: tuple[str, ...]


@dataclass(frozen=True)
class ProviderResult:
    reader_reason: str | None
    selection: Result


def _metadata_reason(capture_format: str | None,
                     capture: FstCapture | GhwCapture | None) -> str | None:
    if capture_format is None:
        return "missing_capture"
    if capture_format not in ("fst", "ghw"):
        return "unsupported_format"
    expected = FstCapture if capture_format == "fst" else GhwCapture
    if capture is None:
        return "missing_capture_metadata"
    if type(capture) is not expected:
        return "capture_format_mismatch"
    values = tuple(vars(capture).values())
    if any(value is None or value == "" or value == () for value in values):
        return "missing_capture_metadata"
    if not isinstance(capture.source_file, Path):
        return "invalid_capture_metadata"
    trace = capture.fst_file if capture_format == "fst" else capture.ghw_file
    if not isinstance(trace, Path):
        return "invalid_capture_metadata"
    hashes = values[2:-1] if isinstance(capture, GhwCapture) else values[2:]
    if not all(isinstance(value, str) for value in hashes):
        return "invalid_capture_metadata"
    if isinstance(capture, GhwCapture) and (not isinstance(capture.run_argv, tuple)
                                            or not all(isinstance(x, str) for x in capture.run_argv)):
        return "invalid_capture_metadata"
    return None


def observe(request: Request, binding: Binding, *, capture_format: str | None,
            capture: FstCapture | GhwCapture | None,
            live_candidate: Candidate | None = None) -> ProviderResult:
    """Read one explicit format and select exact-phase evidence.

    A reader failure can coexist with a selected live candidate if the capture
    metadata is complete and the live candidate independently passes the
    selection contract. Invalid capture metadata blocks selection entirely.
    """
    if not binding.source_verified:
        return ProviderResult("unverified_binding", select_observation(request, binding, ()))
    if live_candidate is not None and not isinstance(live_candidate, Candidate):
        return ProviderResult("invalid_live_candidate", select_observation(request, binding, ()))
    metadata_reason = _metadata_reason(capture_format, capture)
    if metadata_reason is not None:
        return ProviderResult(metadata_reason, select_observation(request, binding, ()))
    if capture_format == "fst":
        assert isinstance(capture, FstCapture)
        read = fst_observation_reader.read_observation(
            request, binding, capture.source_file, capture.fst_file,
            capture.source_sha256, capture.fst_sha256, capture.vcd_sha256)
    else:
        assert isinstance(capture, GhwCapture)
        read = ghw_observation_reader.read_observation(
            request, binding, capture.source_file, capture.ghw_file,
            capture.source_sha256, capture.ghw_sha256,
            capture.hierarchy_sha256, capture.timed_sha256, capture.run_argv)
    candidate = getattr(read, "candidate", None)
    reason = getattr(read, "reason", None)
    expected_result = (fst_observation_reader.ReaderResult if capture_format == "fst"
                       else ghw_observation_reader.ReaderResult)
    if (type(read) is not expected_result
            or (candidate is None) == (reason is None)
            or (candidate is not None and (not isinstance(candidate, Candidate)
                                           or candidate.source != "waveform"
                                           or candidate.phase != "settled-at-timestamp"
                                           or not candidate.phase_verified))
            or (reason is not None and (not isinstance(reason, str) or not reason))):
        candidate, reason = None, "malformed_reader_output"
    candidates = tuple(c for c in (candidate, live_candidate) if c is not None)
    return ProviderResult(reason, select_observation(request, binding, candidates))
