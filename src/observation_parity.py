"""Pure, fail-closed comparison of independently selected waveform results.

This compares logical observations; matching values do not establish a
physical alias between the two format-specific observed paths.
"""

from dataclasses import dataclass
import re

from src.observation_contract import ALPHABET, Rejection, Result


@dataclass(frozen=True)
class LabelledResult:
    format: str
    result: Result | None


@dataclass(frozen=True)
class Comparison:
    status: str
    reason: str | None
    left_format: str
    right_format: str
    left_observed_path: str | None
    right_observed_path: str | None
    left_rejected: tuple[Rejection, ...]
    right_rejected: tuple[Rejection, ...]


def compare_observations(left: LabelledResult, right: LabelledResult) -> Comparison:
    """Accept exactly matching settled logical values from FST and GHW."""
    items = (left, right)
    fst = next((item.result for item in items if item.format == "fst"), None)
    ghw = next((item.result for item in items if item.format == "ghw"), None)
    paths = tuple(item.result.observed_path if item.result else None for item in items)
    rejections = tuple(item.result.rejected if item.result else () for item in items)

    def unresolved(reason: str) -> Comparison:
        return Comparison("unresolved", reason, *labels, *paths, *rejections)

    labels = (left.format, right.format)
    if any(label not in ("fst", "ghw") for label in labels):
        return unresolved("unsupported_format")
    if labels[0] == labels[1]:
        return unresolved("duplicate_format")
    if fst is None or ghw is None:
        return unresolved("absent_result")
    for result in (fst, ghw):
        if (result.selected_source != "waveform" or result.visibility != "visible"
                or not result.observed_path or result.bits is None or result.known_mask is None):
            return unresolved("unselected_result")
        if result.phase != "settled-at-timestamp":
            return unresolved("phase_mismatch")
        if (type(result.logical_path) is not str or not result.logical_path
                or type(result.source_digest) is not str
                or re.fullmatch(r"[0-9a-f]{64}", result.source_digest) is None
                or type(result.observed_path) is not str
                or type(result.bits) is not str or type(result.known_mask) is not str
                or type(result.time_ps) is not int or result.time_ps < 0
                or type(result.width) is not int or result.width <= 0
                or result.index is not None and (type(result.index) is not int or result.index < 0)
                or len(result.bits) != result.width or len(result.known_mask) != result.width
                or any(bit not in ALPHABET for bit in result.bits)
                or any(mask not in "01" for mask in result.known_mask)):
            return unresolved("invalid_result")
    if not fst.logical_path or fst.logical_path != ghw.logical_path:
        return unresolved("logical_path_mismatch")
    if not fst.source_digest or fst.source_digest != ghw.source_digest:
        return unresolved("source_mismatch")
    if fst.time_ps != ghw.time_ps:
        return unresolved("time_mismatch")
    if fst.index != ghw.index:
        return unresolved("index_mismatch")
    if fst.width != ghw.width:
        return unresolved("width_mismatch")
    if fst.known_mask != ghw.known_mask:
        return unresolved("known_mask_mismatch")
    if any(result.known_mask != "".join("1" if bit in "01" else "0" for bit in result.bits)
           for result in (fst, ghw)):
        return unresolved("invalid_result")
    for fbit, gbit, mask in zip(fst.bits, ghw.bits, fst.known_mask):
        if fbit != gbit:
            return unresolved("known_bits_mismatch" if mask == "1" else "unknown_symbols_mismatch")
    return Comparison("equal", None, *labels, *paths, *rejections)
