"""Pure input-boundary checks for the optional normalized fetch address."""

from dataclasses import replace
import builtins
import hashlib
import json
from pathlib import Path

import pytest

from src import Datapath
from src.observation_contract import Binding, Result


SOURCE_SHA = "0836050971b3c6cdd28ac3b1e5719a67fb645161912bef1e472e63995ceb0622"
EXCERPT_SHA = "c18abacd2dc5e5736c05f39ff33c99c70cd4b30158b0371dd0c6f4e01db77d90"
LOGICAL_PATH = "Processor.mem_addr"
LIVE_PATH = "processorci_top.Processor.mem_addr"
EXCERPT = Path(__file__).resolve().parent / "fixtures/m2_picorv32_public_read_batch_retry_excerpt.json"


def pair(address=0x40, time_ps=1000):
    """Synthetic ReadOnly evidence at a cycle-signature PC, not a Pico run."""
    binding = Binding(LOGICAL_PATH, SOURCE_SHA, None, 32, LIVE_PATH, LIVE_PATH, (), True)
    result = Result(LOGICAL_PATH, SOURCE_SHA, time_ps, "ReadOnly", None, 32,
                    "live", "visible", LIVE_PATH, f"{address:032b}", "1" * 32, ())
    return result, binding


class Signal:
    def __init__(self, value):
        self.value = value


class Dut:
    def __init__(self, *, raw_address=None, handshake=True):
        if raw_address is not None:
            self.core_addr = Signal(raw_address)
        self.core_stb = Signal(int(handshake))
        self.core_ack = Signal(int(handshake))
        self.core_we = Signal(0)


def record(dut, result, binding):
    events, seen = [], set()
    Datapath._record_signature_fetch(dut, 7, events, seen,
                                     normalized_result=result, verified_binding=binding)
    return events, seen


def test_accepted_pico_rows_validate_as_inputs_only():
    data = EXCERPT.read_bytes()
    assert hashlib.sha256(data).hexdigest() == EXCERPT_SHA
    excerpt = json.loads(data)
    assert excerpt["pins"]["core_top"]["sha256"] == SOURCE_SHA
    assert [(row["cycle"], row["time_ps"], row["address"])
            for row in excerpt["live"]] == [(2, 34002, 0), (5, 52005, 4)]
    for row in excerpt["live"]:
        assert row["request"] == {
            "logical_path": LOGICAL_PATH, "source_digest": SOURCE_SHA,
            "time_ps": row["time_ps"], "phase": "ReadOnly", "index": None, "width": 32,
        }
        assert row["candidate"]["source"] == "live"
        assert row["candidate"]["phase_verified"] is True
        assert row["candidate"]["observed_path"] == LIVE_PATH
        binding = pair()[1]
        result = Result(**{**row["selection"], "rejected": tuple(row["selection"]["rejected"])})
        assert Datapath._normalized_fetch_address(result, binding) == row["address"]
        assert Datapath._normalized_fetch_address(
            replace(result, phase="settled-at-timestamp"), binding) is None


def test_synthetic_signature_pc_records_without_raw_address():
    result, binding = pair(0x1044)
    assert record(Dut(), result, binding) == (
        [{"cycle": 6, "pc": 0x40}, {"cycle": 7, "pc": 0x44}], {0x40, 0x44})
    assert record(Dut(handshake=False), result, binding) == ([], set())


@pytest.mark.parametrize("change", [
    lambda r, b: (replace(r, source_digest="a" * 64), b),
    lambda r, b: (r, replace(b, source_digest="a" * 64)),
    lambda r, b: (replace(r, logical_path="wrong"), b),
    lambda r, b: (r, replace(b, logical_path="wrong")),
    lambda r, b: (replace(r, observed_path="wrong"), b),
    lambda r, b: (r, replace(b, live_path="wrong")),
    lambda r, b: (replace(r, index=0), b),
    lambda r, b: (r, replace(b, index=0)),
    lambda r, b: (replace(r, width=31), b),
    lambda r, b: (r, replace(b, width=31)),
    lambda r, b: (replace(r, time_ps=-1), b),
    lambda r, b: (replace(r, time_ps=1.5), b),
    lambda r, b: (replace(r, phase="settled-at-timestamp"), b),
    lambda r, b: (r, replace(b, source_verified=False)),
    lambda r, b: (replace(r, bits="U" + r.bits[1:]), b),
    lambda r, b: (replace(r, known_mask="0" + r.known_mask[1:]), b),
    lambda r, b: (replace(r, visibility="unresolved"), b),
    lambda r, b: (replace(r, selected_source="waveform"), b),
    lambda r, b: (None, b),
    lambda r, b: (r, None),
    lambda r, b: (object(), b),
    lambda r, b: (r, object()),
])
def test_invalid_opt_in_refuses_raw_handle_fallback(change):
    result, binding = change(*pair())
    assert record(Dut(raw_address=0x40), result, binding) == ([], set())


def test_invalid_result_does_not_read_raw_address():
    class TrapDut(Dut):
        @property
        def core_addr(self):
            raise AssertionError("raw address was read")

    result, binding = pair()
    assert record(TrapDut(), replace(result, known_mask="0" * 32), binding) == ([], set())


def test_optional_contract_module_absence_refuses_input(monkeypatch):
    original_import = builtins.__import__

    def missing_contract(name, *args, **kwargs):
        if name == "observation_contract":
            raise ImportError("contract unavailable in scratch")
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", missing_contract)
    assert Datapath._normalized_fetch_address(*pair()) is None


@pytest.mark.parametrize("kwargs", [
    {"normalized_result": None},
    {"verified_binding": None},
    {"normalized_result": None, "verified_binding": None},
])
def test_explicit_missing_input_does_not_enable_legacy_fallback(kwargs):
    events, seen = [], set()
    Datapath._record_signature_fetch(Dut(raw_address=0x40), 7, events, seen, **kwargs)
    assert events == [] and seen == set()
