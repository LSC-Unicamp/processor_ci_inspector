"""Bounded reader extension for the one admitted PicoRV32 capture."""

from dataclasses import replace
import hashlib
from pathlib import Path
import subprocess

import pytest

from src import fst_observation_reader as reader
from src.observation_contract import Candidate, Request
from src.observation_provider import FstCapture, observe
from test_m2_picorv32_admission_provider import (
    BITS, CORE, FIXTURES, FST_HASH, PATH, SOURCE_HASH, VCD_HASH, admit, evidence,
)


VCD = FIXTURES / "m2_picorv32_clocked_reset.vcd"
FST = FIXTURES / "m2_picorv32_clocked_reset.fst"


def case(time=34002, phase="settled-at-timestamp"):
    _, samples, *parts = evidence()
    result = admit(*parts)
    assert result.reason is None and result.binding is not None
    request = Request("Processor.mem_addr", SOURCE_HASH, time, phase, None, 32)
    capture = FstCapture(CORE, FST, SOURCE_HASH, FST_HASH, VCD_HASH)
    return request, result.binding, capture, samples


@pytest.mark.parametrize("time", (34002, 52005))
def test_pinned_observe_selects_settled_waveform(time):
    request, binding, capture, _ = case(time)
    result = observe(request, binding, capture_format="fst", capture=capture)
    assert result.reader_reason is None
    assert (result.selection.selected_source, result.selection.bits,
            result.selection.known_mask) == ("waveform", BITS[time], "1" * 32)
    candidate = reader.parse_vcd(VCD.read_bytes(), request, binding).candidate
    assert candidate is not None
    assert (candidate.phase, candidate.phase_verified, candidate.time_ticks,
            candidate.time_unit_ps_proofs, candidate.element_ids) == (
                "settled-at-timestamp", True, time, (1,), ("D",))


def test_readonly_phase_remains_separate(monkeypatch):
    request, binding, capture, samples = case(34002, "ReadOnly")
    # Reuse the pinned converted bytes so public composition needs no conversion.
    wave = reader.parse_vcd(VCD.read_bytes(), request, binding).candidate
    assert wave is not None and wave.phase == "settled-at-timestamp"
    monkeypatch.setattr(reader, "read_observation", lambda *args: reader.ReaderResult(wave, None))
    wave_only = observe(request, binding, capture_format="fst", capture=capture)
    assert wave_only.reader_reason is None
    assert wave_only.selection.selected_source == "unresolved"
    assert wave_only.selection.rejected[0].reason == "phase_mismatch"
    row = samples[0]
    live = Candidate("live", SOURCE_HASH, PATH, row["time_ps"], "ReadOnly", None,
                     32, row["bits"], phase_verified=True)
    selected = observe(request, binding, capture_format="fst", capture=capture,
                       live_candidate=live)
    assert (selected.selection.selected_source, selected.selection.bits,
            selected.selection.known_mask) == (
        "live", BITS[34002], "1" * 32)


@pytest.mark.parametrize("old,new,reason", (
    (b"D mem_addr [31:0]", b"D mem_addr [30:0]", "width_mismatch"),
    (b"D mem_addr [31:0]", b"E mem_addr [31:0]", "identifier_mismatch"),
    (b"D mem_addr [31:0]", b"D other_addr [31:0]", "missing_path"),
    (b"$timescale\n\t1ps", b"$timescale\n\t2ps", "conflicting_timescale"),
    (b"b00000000000000000000000000000000 D", b"b0000000000000000000000000000000X D", "invalid_bits"),
))
def test_selected_declaration_and_event_mutations(old, new, reason):
    request, binding, _, _ = case()
    raw = VCD.read_bytes()
    assert raw.count(old) >= 1
    assert reader.parse_vcd(raw.replace(old, new, 1), request, binding).reason == reason


def test_duplicate_selected_path_id_and_tick():
    request, binding, _, _ = case()
    raw = VCD.read_bytes()
    declaration = b"$var wire 32 D mem_addr [31:0] $end\n"
    assert raw.count(declaration) == 1
    assert reader.parse_vcd(raw.replace(declaration, declaration * 2), request, binding).reason == "duplicate_path"
    other = b"$var wire 32 D other_addr [31:0] $end\n"
    assert reader.parse_vcd(raw.replace(declaration, declaration + other), request, binding).reason == "duplicate_identifier"
    event = b"b00000000000000000000000000000000 D\n"
    assert raw.count(event) == 1
    assert reader.parse_vcd(raw.replace(event, event * 2), request, binding).reason == "ambiguous_events"


def test_limits_and_pins_without_conversion(tmp_path, monkeypatch):
    request, binding, capture, _ = case()
    raw = VCD.read_bytes()
    assert len(raw) == 20520 and hashlib.sha256(raw).hexdigest() == VCD_HASH
    assert reader.parse_vcd(raw + b"x" * (reader.PICO_MAX_VCD - len(raw) + 1),
                            request, binding).reason == "output_size_limit"
    too_large = tmp_path / "core.v"
    too_large.write_bytes(b"x" * (reader.PICO_MAX_SOURCE + 1))
    assert reader.read_observation(request, binding, too_large, FST,
                                   SOURCE_HASH, FST_HASH, VCD_HASH).reason == "input_size_limit"
    too_large = tmp_path / "trace.fst"
    too_large.write_bytes(b"x" * (reader.PICO_MAX_FST + 1))
    assert reader.read_observation(request, binding, CORE, too_large,
                                   SOURCE_HASH, FST_HASH, VCD_HASH).reason == "input_size_limit"
    assert reader.read_observation(request, binding, CORE, FST, SOURCE_HASH,
                                   FST_HASH, "bad").reason == "invalid_pin"
    monkeypatch.setattr(reader, "CONVERTER_SHA256", "0" * 64)
    assert reader.read_observation(request, binding, CORE, FST, SOURCE_HASH,
                                   FST_HASH, VCD_HASH).reason == "unsupported_converter"
    assert reader.parse_vcd(raw, request, replace(binding, waveform_element_ids=("E",))).reason == "width_mismatch"


def test_changed_converted_bytes_fail_digest_without_conversion(monkeypatch):
    request, binding, _, _ = case()
    changed = VCD.read_bytes().replace(b"b00000000000000000000000000000100 D",
                                       b"b00000000000000000000000000001000 D", 1)
    assert changed != VCD.read_bytes()

    def fake_run(*args, **kwargs):
        kwargs["stdout"].write(changed)
        return subprocess.CompletedProcess(args[0], 0)

    monkeypatch.setattr(subprocess, "run", fake_run)
    result = reader.read_observation(request, binding, CORE, FST, SOURCE_HASH,
                                     FST_HASH, VCD_HASH)
    assert result.candidate is None and result.reason == "unsupported_conversion"
