"""Pure admission of one explicitly reviewed source/live/trace identity.

The caller verifies artifact bytes and reviews declarations before constructing
these records. Matching paths, IDs, or values alone are not provenance proofs.
"""

from dataclasses import dataclass
import re
from typing import Literal

from src.observation_contract import Binding


@dataclass(frozen=True)
class Pins:
    source_sha256: str
    wrapper_sha256: str
    run_sha256: str
    trace_sha256: str
    excerpt_sha256: str
    capture_format: Literal["fst", "ghw"]


@dataclass(frozen=True)
class SourceSelection:
    logical_path: str
    source_sha256: str
    wrapper_sha256: str
    instance: str
    port: str
    index: int | None
    width: int


@dataclass(frozen=True)
class LivePath:
    logical_path: str
    source_sha256: str
    wrapper_sha256: str
    run_sha256: str
    excerpt_sha256: str
    path: str
    index: int | None
    width: int
    phase: Literal["ReadOnly"] = "ReadOnly"


@dataclass(frozen=True)
class TraceDeclaration:
    logical_path: str
    source_sha256: str
    wrapper_sha256: str
    run_sha256: str
    trace_sha256: str
    excerpt_sha256: str
    capture_format: str
    path: str
    element_ids: tuple[str, ...]
    index: int | None
    width: int
    phase: Literal["settled-at-timestamp"] = "settled-at-timestamp"


@dataclass(frozen=True)
class ReviewedIdentity:
    """A caller's explicit, independent source and declaration review claim."""

    source_reviewed: bool
    declaration_reviewed: bool
    logical_path: str
    instance: str
    port: str
    index: int | None
    width: int
    live_path: str
    trace_path: str
    element_ids: tuple[str, ...]


Reason = Literal["invalid_pins", "missing_evidence", "ambiguous_evidence",
                 "source_mismatch", "capture_mismatch", "identity_unreviewed",
                 "identity_mismatch", "invalid_declaration"]


@dataclass(frozen=True)
class Admission:
    binding: Binding | None
    reason: Reason | None


def _sha(value: object) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _fail(reason: Reason) -> Admission:
    return Admission(None, reason)


def admit_binding(logical_path: str, index: int | None, width: int, pins: Pins,
                  sources: tuple[SourceSelection, ...],
                  live_paths: tuple[LivePath, ...],
                  declarations: tuple[TraceDeclaration, ...],
                  review: ReviewedIdentity | None) -> Admission:
    """Admit one exact mapping; all competing records for that element fail closed.

    Pins are expected digests supplied independently of the evidence records.
    This function neither hashes files nor verifies the reviewer's assertion.
    """
    if (type(pins) is not Pins or pins.capture_format not in ("fst", "ghw")
            or not all(_sha(v) for v in (pins.source_sha256, pins.wrapper_sha256,
                                         pins.run_sha256, pins.trace_sha256,
                                         pins.excerpt_sha256))):
        return _fail("invalid_pins")
    if (not isinstance(logical_path, str) or not logical_path or type(width) is not int
            or width <= 0 or (index is not None and (type(index) is not int or index < 0))):
        return _fail("identity_mismatch")
    if not all(type(group) is tuple for group in (sources, live_paths, declarations)):
        return _fail("missing_evidence")
    selected = []
    for group in (sources, live_paths, declarations):
        matches = tuple(row for row in group if getattr(row, "logical_path", None) == logical_path)
        if not matches:
            return _fail("missing_evidence")
        if len(matches) != 1:
            return _fail("ambiguous_evidence")
        selected.append(matches[0])
    source, live, trace = selected
    if (type(source) is not SourceSelection or type(live) is not LivePath
            or type(trace) is not TraceDeclaration):
        return _fail("missing_evidence")
    if (source.source_sha256 != pins.source_sha256 or source.wrapper_sha256 != pins.wrapper_sha256
            or live.source_sha256 != pins.source_sha256 or live.wrapper_sha256 != pins.wrapper_sha256
            or trace.source_sha256 != pins.source_sha256 or trace.wrapper_sha256 != pins.wrapper_sha256):
        return _fail("source_mismatch")
    if (live.run_sha256 != pins.run_sha256 or trace.run_sha256 != pins.run_sha256
            or live.excerpt_sha256 != pins.excerpt_sha256
            or trace.excerpt_sha256 != pins.excerpt_sha256
            or trace.trace_sha256 != pins.trace_sha256
            or trace.capture_format != pins.capture_format):
        return _fail("capture_mismatch")
    if (source.index != index or live.index != index or trace.index != index
            or source.width != width or live.width != width or trace.width != width
            or not source.instance or not source.port or not live.path or not trace.path
            or live.phase != "ReadOnly" or trace.phase != "settled-at-timestamp"):
        return _fail("identity_mismatch")
    ids = trace.element_ids
    if (type(ids) is not tuple or len(ids) not in (1, width)
            or any(not isinstance(x, str) or not x for x in ids)
            or len(set(ids)) != len(ids)):
        return _fail("invalid_declaration")
    if (type(review) is not ReviewedIdentity or review.source_reviewed is not True
            or review.declaration_reviewed is not True):
        return _fail("identity_unreviewed")
    if ((review.logical_path, review.instance, review.port, review.index, review.width,
         review.live_path, review.trace_path, review.element_ids)
            != (logical_path, source.instance, source.port, index, width,
                live.path, trace.path, ids)):
        return _fail("identity_mismatch")
    return Admission(Binding(logical_path, pins.source_sha256, index, width,
                             live.path, trace.path, ids, True), None)
