"""One counted Ibex public replay and pure saved-VCD rejection controls."""

from dataclasses import replace
import hashlib
from pathlib import Path
import subprocess

import pytest

from src import fst_observation_reader as reader
from src.observation_contract import Binding, Request, select_observation
from src.observation_provider import FstCapture, observe


SOURCE = Path("/home/gabcro/Code/Processor_CI/RV-Bench/cores/ibex/rtl/ibex_top.sv")
FST = Path("/tmp/m2-ibex-live-fst-49977827/dump.fst")
VCD = Path("/tmp/m2-ibex-live-fst-49977827/dump.vcd")
PATH = reader.IBEX_PATH
BITS = "00000000000000000000000010000000"


def saved(path, digest, size):
    if not path.is_file():
        pytest.fail(f"unsupported: missing saved artifact {path}")
    data = path.read_bytes()
    assert (len(data), hashlib.sha256(data).hexdigest()) == (size, digest)
    return data


def binding():
    # Exact fields of the public admission result established by the admission test.
    return Binding("Processor.instr_addr_o", reader.IBEX_SOURCE_SHA256, None,
                   32, PATH, PATH, (reader.IBEX_ID,), True)


def request(t=5000, phase="settled-at-timestamp"):
    return Request("Processor.instr_addr_o", reader.IBEX_SOURCE_SHA256,
                   t, phase, None, 32)


def artifacts():
    saved(SOURCE, reader.IBEX_SOURCE_SHA256, 55792)
    saved(FST, reader.IBEX_FST_SHA256, 30497)
    return saved(VCD, reader.IBEX_VCD_SHA256, 186216)


def test_one_counted_public_ibex_replay(monkeypatch):
    vcd = artifacts()
    saved(reader.CONVERTER, reader.CONVERTER_SHA256,
          reader.CONVERTER.stat().st_size)
    capture = FstCapture(SOURCE, FST, reader.IBEX_SOURCE_SHA256,
                         reader.IBEX_FST_SHA256, reader.IBEX_VCD_SHA256)
    original = reader.subprocess.run
    count = 0

    def counted(*args, **kwargs):
        nonlocal count
        assert args[0] == (str(reader.CONVERTER), str(FST))
        count += 1
        assert count == 1, "conversion budget exceeded"
        return original(*args, **kwargs)

    monkeypatch.setattr(reader.subprocess, "run", counted)
    result = observe(request(), binding(), capture_format="fst", capture=capture)
    assert count == 1
    assert result.reader_reason is None
    selected = result.selection
    assert (selected.selected_source, selected.observed_path, selected.bits,
            selected.known_mask, selected.phase, selected.time_ps) == (
                "waveform", PATH, BITS, "1" * 32, "settled-at-timestamp", 5000)
    for t in (5000, 15000):
        parsed = reader.parse_vcd(vcd, request(t), binding())
        assert parsed.reason is None
        candidate = parsed.candidate
        assert candidate is not None
        assert (candidate.source, candidate.source_digest, candidate.observed_path,
                candidate.element_ids, candidate.width, candidate.bits,
                candidate.phase, candidate.phase_verified, candidate.time_ps,
                candidate.time_ticks, candidate.time_unit_ps_proofs) == (
                    "waveform", reader.IBEX_SOURCE_SHA256, PATH, ("J#",),
                    32, BITS, "settled-at-timestamp", True, t, t, (1,))
        readonly = select_observation(request(t, "ReadOnly"), binding(), (candidate,))
        assert readonly.selected_source == "unresolved"
        assert [(x.source, x.reason) for x in readonly.rejected] == [
            ("waveform", "phase_mismatch")]
    assert count == 1


@pytest.mark.parametrize("before,after,reason", [
    (b"J# instr_addr_o [31:0]", b"K# instr_addr_o [31:0]", "identifier_mismatch"),
    (b"J# instr_addr_o [31:0]", b"J# instr_addr_o [32:1]", "width_mismatch"),
    (b"J# instr_addr_o [31:0]", b"J# other_addr_o [31:0]", "missing_path"),
    (b"b00000000000000000000000010000000 J#", b"b0000000000000000000000001000000X J#", "invalid_bits"),
    (b"b00000000000000000000000010000000 J#", b"b00000000000000000000000010000000 K#", "missing_value"),
    (b"[31:1]", b"[31:0]", "width_mismatch"),
    (b"$timescale\n\t1ps", b"$timescale\n\t1ns", "conflicting_timescale"),
    (b"#15000", b"#5000", "malformed_vcd"),
])
def test_mutated_saved_vcd(before, after, reason):
    raw = artifacts()
    assert before in raw
    changed = raw.replace(before, after, 1)
    assert reader.parse_vcd(changed, request(), binding()).reason == reason


def test_duplicate_selected_and_ambiguous_event():
    raw = artifacts()
    selected = b"$var wire 32 J# instr_addr_o [31:0] $end"
    duplicate = raw.replace(selected,
                            selected + b"\n$var wire 32 J# duplicate [31:0] $end", 1)
    assert reader.parse_vcd(duplicate, request(), binding()).reason == "duplicate_identifier"
    event = b"b00000000000000000000000010000000 J#"
    assert reader.parse_vcd(raw.replace(event, event + b"\n" + event, 1),
                            request(), binding()).reason == "ambiguous_events"


def test_pins_and_limits_fail_before_converter(monkeypatch, tmp_path):
    artifacts()
    monkeypatch.setattr(reader.subprocess, "run", lambda *a, **k: pytest.fail("unexpected conversion"))
    args = (request(), binding(), SOURCE, FST, reader.IBEX_SOURCE_SHA256,
            reader.IBEX_FST_SHA256, reader.IBEX_VCD_SHA256)
    assert reader.read_observation(*args[:-2], "0" * 64, args[-1]).reason == "fst_hash_mismatch"
    assert reader.read_observation(*args[:-1], "0" * 64).reason == "unsupported_conversion"
    assert reader.read_observation(*args[:4], "0" * 64, *args[5:]).reason == "invalid_pin"
    assert reader.read_observation(*args[:3], tmp_path / "missing.fst", *args[4:]).reason == "unsupported_conversion"
    monkeypatch.setattr(reader, "CONVERTER_SHA256", "0" * 64)
    assert reader.read_observation(*args).reason == "unsupported_converter"
    monkeypatch.setattr(reader, "CONVERTER_SHA256", "727e1d46c9e0163a2e9fe393dfaab5b73f13915d98d433ffbfc3456ba678c622")
    monkeypatch.setattr(reader, "IBEX_SAVED_VCD", tmp_path / "missing.vcd")
    assert reader.read_observation(*args).reason == "unsupported_conversion"
    assert reader.parse_vcd(b"x" * (reader.IBEX_MAX_VCD + 1), request(), binding()).reason == "output_size_limit"
    large_source = tmp_path / "large.sv"
    large_source.write_bytes(b"x" * (reader.IBEX_MAX_SOURCE + 1))
    assert reader.read_observation(*args[:2], large_source, *args[3:]).reason == "input_size_limit"
    large_fst = tmp_path / "large.fst"
    large_fst.write_bytes(b"x" * (reader.IBEX_MAX_FST + 1))
    assert reader.read_observation(*args[:3], large_fst, *args[4:]).reason == "input_size_limit"


def test_mocked_converter_errors_and_drift(monkeypatch):
    raw = artifacts()
    args = (request(), binding(), SOURCE, FST, reader.IBEX_SOURCE_SHA256,
            reader.IBEX_FST_SHA256, reader.IBEX_VCD_SHA256)
    monkeypatch.setattr(reader.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a[0], 1))
    assert reader.read_observation(*args).reason == "converter_failed"

    def timeout(*a, **k):
        raise subprocess.TimeoutExpired(a[0], 5)

    monkeypatch.setattr(reader.subprocess, "run", timeout)
    assert reader.read_observation(*args).reason == "converter_timeout"

    def output(data):
        def fake(*a, **k):
            k["stdout"].write(data)
            return subprocess.CompletedProcess(a[0], 0)
        return fake

    monkeypatch.setattr(reader.subprocess, "run", output(raw.replace(b"1ps", b"1ns", 1)))
    assert reader.read_observation(*args).reason == "unsupported_conversion"
    monkeypatch.setattr(reader.subprocess, "run", output(raw.replace(
        b"Sat Dec 12 08:48:08 2026", b"Sun Dec 13 08:48:08 2026", 1)))
    assert reader.read_observation(*args).candidate is not None


def test_date_only_normalization_is_byte_strict():
    raw = artifacts()
    changed = raw.replace(b"Sat Dec 12 08:48:08 2026", b"Sun Dec 13 08:48:08 2026", 1)
    assert reader._ibex_without_date(changed) == reader._ibex_without_date(raw)
    assert reader._ibex_without_date(raw.replace(b"1ps", b"1ns", 1)) != reader._ibex_without_date(raw)
    assert reader._ibex_without_date(raw.replace(b"$date", b"$bad!", 1)) is None
