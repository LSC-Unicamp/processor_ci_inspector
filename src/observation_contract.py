"""Fail-closed selection of one source-bound observation.

Bindings and candidate evidence are supplied by a caller that has verified the
source and capture. This module selects evidence; it does not decode a trace.
"""

from dataclasses import dataclass
import re
from typing import Literal


Phase = Literal["ReadOnly", "settled-at-timestamp"]
Source = Literal["live", "waveform", "unresolved"]
ALPHABET = frozenset("01UXZWLH-")


@dataclass(frozen=True)
class Request:
    logical_path: str
    source_digest: str
    time_ps: int
    phase: str
    index: int | None
    width: int


@dataclass(frozen=True)
class Binding:
    """An explicit, source-verified map; equal values cannot create it."""

    logical_path: str
    source_digest: str
    index: int | None
    width: int
    live_path: str
    waveform_path: str
    waveform_element_ids: tuple[str, ...]
    source_verified: bool


@dataclass(frozen=True)
class Candidate:
    source: Literal["live", "waveform"]
    source_digest: str
    observed_path: str
    time_ps: int
    phase: str
    index: int | None
    width: int
    bits: str | None
    visible: bool = True
    phase_verified: bool = False
    element_ids: tuple[str, ...] = ()
    # Waveforms: one verified physical unit and the raw trace timestamp.
    time_unit_ps_proofs: tuple[int, ...] = ()
    time_ticks: int | None = None
    time_unit_fs_proofs: tuple[int, ...] = ()


@dataclass(frozen=True)
class Rejection:
    source: Source
    reason: str


@dataclass(frozen=True)
class Result:
    logical_path: str
    source_digest: str
    time_ps: int
    phase: str
    index: int | None
    width: int
    selected_source: Source
    visibility: str
    observed_path: str | None
    bits: str | None
    known_mask: str | None
    rejected: tuple[Rejection, ...]


def _reason(request: Request, binding: Binding, candidate: Candidate) -> str | None:
    if candidate.source not in ("live", "waveform"):
        return "unsupported_source"
    if not re.fullmatch(r"[0-9a-f]{64}", request.source_digest):
        return "invalid_source_digest"
    if (not binding.source_verified or not request.logical_path
            or not binding.live_path or not binding.waveform_path
            or binding.logical_path != request.logical_path):
        return "unverified_binding"
    if binding.source_digest != request.source_digest or candidate.source_digest != request.source_digest:
        return "source_mismatch"
    if binding.index != request.index or candidate.index != request.index:
        return "index_mismatch"
    if binding.width != request.width or candidate.width != request.width or request.width <= 0:
        return "width_mismatch"
    expected_path = binding.live_path if candidate.source == "live" else binding.waveform_path
    if candidate.observed_path != expected_path:
        return "path_mismatch"
    if candidate.time_ps != request.time_ps or request.time_ps < 0:
        return "time_mismatch"
    if candidate.source == "waveform":
        ps_units = candidate.time_unit_ps_proofs
        fs_units = candidate.time_unit_fs_proofs
        if type(ps_units) is not tuple or type(fs_units) is not tuple:
            return "time_unit_conflict"
        if not ps_units and not fs_units:
            return "time_unit_absent"
        units = ps_units or fs_units
        if ((bool(ps_units) == bool(fs_units))
                or len(units) != 1
                or type(units[0]) is not int
                or units[0] <= 0):
            return "time_unit_conflict"
        if type(candidate.time_ticks) is not int or candidate.time_ticks < 0:
            return "time_mismatch"
        if (candidate.time_ticks * units[0]
                != request.time_ps * (1 if ps_units else 1000)):
            return "time_mismatch"
        if (not binding.waveform_element_ids
                or len(binding.waveform_element_ids) not in (1, request.width)
                or len(set(binding.waveform_element_ids)) != len(binding.waveform_element_ids)
                or candidate.element_ids != binding.waveform_element_ids):
            return "ambiguous_element_ids"
    if not candidate.visible or candidate.bits is None:
        return "missing_handle" if candidate.source == "live" else "not_visible"
    if not candidate.phase_verified:
        return "phase_unverified"
    if candidate.phase != request.phase:
        return "phase_mismatch"
    if len(candidate.bits) != request.width:
        return "width_mismatch"
    if any(bit not in ALPHABET for bit in candidate.bits):
        return "invalid_bits"
    return None


def select_observation(
    request: Request, binding: Binding, candidates: tuple[Candidate, ...]
) -> Result:
    """Select exact-phase evidence, retaining every rejected candidate reason."""

    rejected: list[Rejection] = []
    accepted: list[Candidate] = []
    if request.phase not in ("ReadOnly", "settled-at-timestamp"):
        rejected.append(Rejection("unresolved", "unsupported_phase"))
    else:
        if not candidates:
            rejected.append(Rejection("unresolved", "no_candidate"))
        for candidate in candidates:
            reason = _reason(request, binding, candidate)
            if reason is None:
                accepted.append(candidate)
            else:
                rejected.append(Rejection(candidate.source, reason))
    if accepted and len({candidate.bits for candidate in accepted}) > 1:
        rejected.extend(Rejection(candidate.source, "value_conflict") for candidate in accepted)
        accepted.clear()
    # A settled waveform is preferred; exact-phase live evidence is the fallback.
    chosen = next((c for c in accepted if c.source == "waveform"), None)
    if chosen is None and accepted:
        chosen = accepted[0]
    if chosen is None:
        return Result(request.logical_path, request.source_digest, request.time_ps,
                      request.phase, request.index, request.width, "unresolved",
                      "unresolved", None, None, None, tuple(rejected))
    assert chosen.bits is not None
    return Result(request.logical_path, request.source_digest, request.time_ps,
                  request.phase, request.index, request.width, chosen.source,
                  "visible", chosen.observed_path, chosen.bits,
                  "".join("1" if bit in "01" else "0" for bit in chosen.bits),
                  tuple(rejected))
