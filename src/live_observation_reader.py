"""Bounded Cocotb ReadOnly capture from explicitly reviewed live bindings.

``source_verified`` is a caller assertion. This module checks the live handle;
it does not establish source-to-handle provenance for arbitrary designs.
"""

from dataclasses import dataclass
import re
from typing import Callable, Awaitable

from src.observation_contract import ALPHABET, Binding, Candidate, Request


@dataclass(frozen=True)
class LiveRead:
    request: Request
    binding: Binding
    # Required for indexed handles; supplied by the reviewed live evidence.
    array_range: tuple[int, ...] | None = None


@dataclass(frozen=True)
class LiveResult:
    candidate: Candidate | None
    reason: str | None


def _failure(reason: str) -> LiveResult:
    return LiveResult(None, reason)


def _find(parent, name):
    try:
        return getattr(parent, name), None
    except (AttributeError, KeyError, IndexError):
        return None, "missing_handle"
    except Exception:
        return None, "handle_error"


def _sample(dut, item: LiveRead, time_ps: int) -> LiveResult:
    request, binding = item.request, item.binding
    if request.phase != "ReadOnly":
        return _failure("unsupported_phase")
    if not binding.source_verified:
        return _failure("unverified_binding")
    if not re.fullmatch(r"[0-9a-f]{64}", request.source_digest):
        return _failure("invalid_source_digest")
    if request.source_digest != binding.source_digest:
        return _failure("source_mismatch")
    if request.index != binding.index:
        return _failure("index_mismatch")
    if (request.logical_path != binding.logical_path
            or request.width != binding.width or request.width <= 0):
        return _failure("binding_mismatch")
    if request.time_ps != time_ps or request.time_ps < 0:
        return _failure("time_mismatch")
    root = getattr(dut, "_path", None)
    path = binding.live_path
    if not isinstance(root, str) or not isinstance(path, str) or not path.startswith(root + "."):
        return _failure("path_mismatch")
    parts = path[len(root) + 1:].split(".")
    if not parts or any(not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*(?:\[[0-9]+\])?", p) for p in parts):
        return _failure("path_mismatch")
    handle = dut
    current = root
    for part in parts:
        match = re.fullmatch(r"([A-Za-z_][A-Za-z_0-9]*)(?:\[([0-9]+)\])?", part)
        assert match is not None
        name, index_text = match.groups()
        handle, reason = _find(handle, name)
        if reason:
            return _failure(reason)
        current += "." + name
        if getattr(handle, "_path", None) != current:
            return _failure("path_mismatch")
        if index_text is not None:
            index = int(index_text)
            if (request.index != index or item.array_range is None
                    or len(item.array_range) == 0 or len(set(item.array_range)) != len(item.array_range)):
                return _failure("index_mismatch")
            try:
                actual_range = tuple(handle.range)
            except Exception:
                return _failure("array_range_unavailable")
            if actual_range != item.array_range:
                return _failure("array_range_mismatch")
            if index not in actual_range:
                return _failure("index_mismatch")
            try:
                handle = handle[index]
            except (AttributeError, KeyError, IndexError):
                return _failure("missing_handle")
            except Exception:
                return _failure("handle_error")
            current += f"[{index}]"
            if getattr(handle, "_path", None) != current:
                return _failure("path_mismatch")
        elif part == parts[-1] and request.index is not None:
            return _failure("index_mismatch")
    if current != path:
        return _failure("path_mismatch")
    try:
        width = len(handle)
    except Exception:
        return _failure("width_unavailable")
    if width != request.width:
        return _failure("width_mismatch")
    try:
        bits = str(handle.value).upper()
    except Exception:
        return _failure("value_read_error")
    if len(bits) != request.width:
        return _failure("bit_length_mismatch")
    if any(bit not in ALPHABET for bit in bits):
        return _failure("invalid_bits")
    return LiveResult(Candidate("live", binding.source_digest, path, time_ps,
                                "ReadOnly", request.index, request.width, bits,
                                phase_verified=True), None)


async def read_batch(dut, items: tuple[LiveRead, ...], *,
                     readonly: Callable[[], Awaitable] | None = None,
                     get_time_ps: Callable[[], int] | None = None) -> tuple[LiveResult, ...]:
    """Await one ReadOnly trigger, then sample all items at that exact ps time."""
    if not items:
        return ()
    if readonly is None or get_time_ps is None:
        from cocotb.triggers import ReadOnly
        from cocotb.utils import get_sim_time
        readonly = readonly or ReadOnly
        get_time_ps = get_time_ps or (lambda: int(get_sim_time(unit="ps")))
    try:
        await readonly()
        time_ps = get_time_ps()
    except Exception:
        return tuple(_failure("phase_unverified") for _ in items)
    if type(time_ps) is not int:
        return tuple(_failure("phase_unverified") for _ in items)
    return tuple(_sample(dut, item, time_ps) for item in items)
