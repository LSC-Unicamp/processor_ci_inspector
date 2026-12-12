"""Explicit M2-OBS simulator routing for the finite, pinned reader profiles.

The caller supplies a reviewed source Binding and any independent live evidence.
This policy does not establish binding provenance or capture a live handle.
"""

from dataclasses import dataclass
import re

from src.observation_contract import Binding, Candidate, Request, Result, select_observation
from src.observation_provider import FstCapture, GhwCapture, observe


_FORMATS = {"Verilator": "fst", "GHDL": "ghw", "NVC": "fst"}


@dataclass(frozen=True)
class PolicyResult:
    selected_format: str | None
    selected_source: str
    reason: str | None
    selection: Result


def _request_reason(request: Request, binding: Binding) -> str | None:
    if (type(request.source_digest) is not str
            or re.fullmatch(r"[0-9a-f]{64}", request.source_digest) is None):
        return "invalid_source_digest"
    if (not binding.source_verified or not request.logical_path
            or not binding.live_path or not binding.waveform_path
            or binding.logical_path != request.logical_path):
        return "unverified_binding"
    if binding.source_digest != request.source_digest:
        return "source_mismatch"
    if binding.index != request.index or (request.index is not None
                                          and (type(request.index) is not int or request.index < 0)):
        return "index_mismatch"
    if (binding.width != request.width or type(request.width) is not int
            or request.width <= 0):
        return "width_mismatch"
    if type(request.time_ps) is not int or request.time_ps < 0:
        return "time_mismatch"
    return None


def route_observation(request: Request, binding: Binding, *, simulator: str,
                      capture: FstCapture | GhwCapture | None = None,
                      live_candidate: Candidate | None = None) -> PolicyResult:
    """Select one exact-phase observation, retaining reader and contract reasons.

    ``selected_format`` identifies a selected waveform only. Live evidence has
    no waveform format, including when it follows a failed reader.
    """
    def finish(reason: str | None, selection: Result) -> PolicyResult:
        if reason is None and selection.selected_source == "unresolved":
            reason = ("conflicting_evidence" if any(r.reason == "value_conflict"
                                                    for r in selection.rejected)
                      else "contract_rejection")
        return PolicyResult(_FORMATS[simulator] if selection.selected_source == "waveform" else None,
                            selection.selected_source, reason, selection)

    # No reader or live selection is allowed for an unknown simulator or phase.
    if type(simulator) is not str or simulator not in _FORMATS:
        return PolicyResult(None, "unresolved", "unknown_simulator",
                            select_observation(request, binding, ()))
    if request.phase not in ("ReadOnly", "settled-at-timestamp"):
        return finish("unsupported_phase", select_observation(request, binding, ()))
    if live_candidate is not None and type(live_candidate) is not Candidate:
        return finish("invalid_live_candidate", select_observation(request, binding, ()))
    if live_candidate is not None and live_candidate.source != "live":
        return finish("invalid_live_candidate", select_observation(request, binding, ()))
    reason = _request_reason(request, binding)
    if reason is not None:
        return finish(reason, select_observation(request, binding, ()))

    live = (live_candidate,) if live_candidate is not None else ()
    if request.phase == "ReadOnly":
        selection = select_observation(request, binding, live)
        return finish(None if live else "missing_live_candidate", selection)

    expected = FstCapture if _FORMATS[simulator] == "fst" else GhwCapture
    if capture is not None and type(capture) is not expected:
        return finish("capture_format_mismatch", select_observation(request, binding, ()))
    if capture is None:
        return finish("missing_capture_metadata", select_observation(request, binding, live))
    provided = observe(request, binding, capture_format=_FORMATS[simulator],
                       capture=capture, live_candidate=live_candidate)
    return finish(provided.reader_reason, provided.selection)
