"""Source-only checks for the pinned NVC FST reader subset."""

from dataclasses import replace
import hashlib
import importlib.util
from pathlib import Path

import pytest

from src.fst_observation_reader import parse_vcd, read_observation
from src.observation_contract import Request, select_observation
from src.observation_provider import FstCapture, observe


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "m2_nvc_binding_provenance_for_reader", ROOT / "tests/test_m2_nvc_binding_provenance.py")
assert spec and spec.loader
provenance = importlib.util.module_from_spec(spec)
spec.loader.exec_module(provenance)
VCD = ROOT / "tests/fixtures/m2_parity_nvc_live.vcd"
FST = ROOT / "tests/fixtures/m2_parity_nvc_live.fst"
SOURCE_PIN = provenance.SOURCE_PIN
FST_PIN = provenance.TRACE_PIN
VCD_PIN = provenance.VCD_PIN
EXPECTED = {
    5000: {"internal_word": "00000000", "words[0]": "00000000",
           "words[1]": "01010101", "sentinel": "UUUUUUUU"},
    15000: {"internal_word": "10100011", "words[0]": "10100011",
            "words[1]": "01011100", "sentinel": "UUUUUUUU"},
}


@pytest.fixture(scope="module")
def fixture_data(tmp_path_factory):
    core, wrapper = provenance.literals()
    excerpt = VCD.with_name("m2_nvc_live_excerpt.json").read_bytes()
    vcd = VCD.read_bytes()
    assert hashlib.sha256(core).hexdigest() == SOURCE_PIN
    assert hashlib.sha256(wrapper).hexdigest() == provenance.WRAPPER_PIN
    assert (len(excerpt), hashlib.sha256(excerpt).hexdigest()) == (2502, provenance.EXCERPT_PIN)
    assert (len(vcd), hashlib.sha256(vcd).hexdigest()) == (877, VCD_PIN)
    assert (FST.stat().st_size, hashlib.sha256(FST.read_bytes()).hexdigest()) == (498, FST_PIN)
    assert provenance.source_ok(core, wrapper)
    run = provenance.load_excerpt(excerpt)
    assert provenance.excerpt_ok(run)
    declarations = provenance.parse_declarations(vcd)
    assert provenance.trace_ok(declarations)
    source = tmp_path_factory.mktemp("nvc_reader") / "parity_core.vhd"
    source.write_bytes(core)
    return vcd, source, core, wrapper, run, declarations


def pair(fixture_data, field, time=5000, phase="settled-at-timestamp"):
    _, _, core, wrapper, run, declarations = fixture_data
    binding = provenance.bind(field, time, core, wrapper, run, declarations)
    assert binding is not None
    return Request(binding.logical_path, SOURCE_PIN, time, phase, binding.index, 8), binding


@pytest.mark.parametrize("time", (5000, 15000))
@pytest.mark.parametrize("field", tuple(provenance.SELECTED))
def test_in_memory_selected_values_and_phase(fixture_data, field, time):
    request, binding = pair(fixture_data, field, time)
    read = parse_vcd(fixture_data[0], request, binding)
    assert read.reason is None
    candidate = read.candidate
    assert candidate is not None
    assert (candidate.bits, candidate.observed_path, candidate.element_ids,
            candidate.index, candidate.width, candidate.phase, candidate.time_ticks,
            candidate.time_unit_fs_proofs, candidate.time_unit_ps_proofs) == (
                EXPECTED[time][field], binding.waveform_path, binding.waveform_element_ids,
                binding.index, 8, "settled-at-timestamp", time * 1000, (1,), ())
    selected = select_observation(request, binding, (candidate,))
    assert (selected.selected_source, selected.bits, selected.known_mask) == (
        "waveform", EXPECTED[time][field],
        "00000000" if field == "sentinel" else "11111111")
    readonly = select_observation(replace(request, phase="ReadOnly"), binding, (candidate,))
    assert readonly.selected_source == "unresolved"
    assert readonly.rejected[0].reason == "phase_mismatch"


@pytest.mark.parametrize("old,new,reason", (
    (b"internal_word[7:0]", b"other_word[7:0]", "missing_path"),
    (b"8 & internal_word", b"8 ? internal_word", "identifier_mismatch"),
    (b"8 & internal_word", b"7 & internal_word", "width_mismatch"),
    (b"internal_word[7:0]", b"internal_word[6:0]", "width_mismatch"),
    (b"$timescale\n\t1fs", b"$timescale\n\t1ps", "conflicting_timescale"),
    (b"$scope vhdl_architecture u_core", b"$scope module u_core", "malformed_vcd"),
    (b"$var logic 8 & internal_word[7:0] $end", b"$var logic 8 & internal_word [7:0] $end", "width_mismatch"),
    (b"$var logic 8 & internal_word[7:0] $end", b"$var logic 8 & internal_word[7:0] $end\n$var logic 8 * internal_word[7:0] $end", "duplicate_path"),
    (b"8 ' words[0]", b"8 & words[0]", "duplicate_identifier"),
    (b"8 # data_in[7:0]", b"8 & data_in[7:0]", "duplicate_identifier"),
    (b"bUUUUUUUU )", b"bUUUUUUUX )", "invalid_bits"),
    (b"bUUUUUUUU )", b"bUUUUUUU )", "width_mismatch"),
    (b"b00000000 #", b"b0000000 #", "width_mismatch"),
    (b"1\"", b"X\"", "invalid_bits"),
    (b"b00000000 &\n", b"b00000000 &\nb00000000 &\n", "ambiguous_events"),
    (b"bUUUUUUUU )", b"bUUUUUUUU ?", "malformed_vcd"),
))
def test_in_memory_rejections(fixture_data, old, new, reason):
    request, binding = pair(fixture_data, "internal_word")
    if old.startswith(b"bUU"):
        request, binding = pair(fixture_data, "sentinel")
    data = fixture_data[0].replace(old, new, 1)
    assert data != fixture_data[0]
    result = parse_vcd(data, request, binding)
    assert result.candidate is None and result.reason == reason


def test_index_and_missing_earlier_value(fixture_data):
    request, binding = pair(fixture_data, "words[0]")
    assert parse_vcd(fixture_data[0], replace(request, index=1), binding).reason == "index_mismatch"
    assert parse_vcd(fixture_data[0], request,
                     replace(binding, waveform_path=binding.waveform_path.replace("[0]", "[1]"))).reason == "index_mismatch"
    data = fixture_data[0].replace(b"bUUUUUUUU &\n", b"").replace(b"b00000000 &\n", b"")
    request, binding = pair(fixture_data, "internal_word")
    assert parse_vcd(data, request, binding).reason == "missing_value"


def test_pinned_reader_and_provider(fixture_data):
    _, source, *_ = fixture_data
    request, binding = pair(fixture_data, "sentinel", 15000)
    read = read_observation(request, binding, source, FST, SOURCE_PIN, FST_PIN, VCD_PIN)
    assert read.reason is None and read.candidate is not None
    assert read.candidate.bits == "UUUUUUUU"
    capture = FstCapture(source, FST, SOURCE_PIN, FST_PIN, VCD_PIN)
    result = observe(request, binding, capture_format="fst", capture=capture)
    assert result.reader_reason is None
    assert (result.selection.selected_source, result.selection.bits,
            result.selection.known_mask) == ("waveform", "UUUUUUUU", "00000000")
    wrong_pin = replace(capture, vcd_sha256="0" * 64)
    from unittest.mock import patch
    with patch("src.observation_provider.fst_observation_reader.read_observation",
               return_value=replace(read, candidate=None, reason="unsupported_conversion")):
        failed = observe(request, binding, capture_format="fst", capture=wrong_pin)
    assert failed.reader_reason == "unsupported_conversion"
    assert failed.selection.selected_source == "unresolved"
    assert failed.selection.rejected[0].reason == "no_candidate"
