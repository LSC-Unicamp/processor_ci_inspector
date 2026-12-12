"""Finite composition checks using the committed parity captures."""

import importlib.util
from dataclasses import replace
from pathlib import Path

import pytest

from src import fst_observation_reader
from src.observation_contract import Candidate, Request
from src.observation_provider import FstCapture, GhwCapture, observe


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "m2_binding_provenance_for_provider", ROOT / "tests/test_m2_binding_provenance.py")
assert spec and spec.loader
provenance = importlib.util.module_from_spec(spec)
spec.loader.exec_module(provenance)

SV = "c5ae5537ca8eebc339b1058ccc6719a87efe3c02a5c64b3d386e3b2fbd510baf"
FST = "150f3c945a6b3bcaeecdba1bd842ec31956128e2f683cd07f9ce30981977e308"
VCD = "0e8a436ffba406b279978ebd20380c2cc3cd6a825d91f117cc99c33bb8b28680"
VHDL = "34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0"
GHW = "de5e1f1ab1fb901080288b4822ccc0eac97b43312861045d95dc531e19319427"
HIERARCHY = "2896055913ab5fa17a7fc5c76701343827892f56814056b6497f96d4e4f642bf"
TIMED = "5caa587de1b3d873aa02d160bde8de46b858ed64e4cacbb36211052f172825a1"
GHW_ARGV = ("/usr/bin/ghdl", "-r", "--std=08", "--time-resolution=ps",
            "--workdir=sim_build", "-Psim_build", "--work=work", "processorci_top",
            "--vpi=/tmp/hdl4b-cocotb-2.1/lib/python3.13/site-packages/cocotb/libs/libcocotbvpi_ghdl.so",
            "--wave=trace.ghw")
EXPECTED = {
    ("verilator", 5000): ("00000000", "00000000", "01010101"),
    ("verilator", 15000): ("10100011", "10100011", "01011100"),
    ("ghdl", 5000): ("00000000", "00000000", "01010101", "UUUUUUUU"),
    ("ghdl", 15000): ("10100011", "10100011", "01011100", "UUUUUUUU"),
}
# ReadOnly bits transcribed from the accepted same-run Cocotb reports whose
# hashes are recorded in the composition checkpoint. They are separate from
# the bounded readers' settled waveform outputs.
LIVE_BITS = {
    ("verilator", 5000): ("00000000", "00000000", "01010101"),
    ("verilator", 15000): ("10100011", "10100011", "01011100"),
    ("ghdl", 5000): ("00000000", "00000000", "01010101", "UUUUUUUU"),
    ("ghdl", 15000): ("10100011", "10100011", "01011100", "UUUUUUUU"),
}


@pytest.fixture(scope="module")
def evidence(tmp_path_factory):
    runs = provenance.load_excerpt(provenance.EXCERPT.read_text())["runs"]
    sources = provenance.literals()
    directory = tmp_path_factory.mktemp("provider_sources")
    paths = {}
    for frontend, name in (("verilator", "SV_CORE"), ("ghdl", "VHDL_CORE")):
        path = directory / ("parity_core.sv" if frontend == "verilator" else "parity_core.vhd")
        path.write_bytes(sources[name])
        paths[frontend] = path
    return runs, sources, paths


def case(evidence, frontend, field="internal_word", time=5000, phase="settled-at-timestamp"):
    runs, sources, paths = evidence
    core_name, _, wrapper_name, *_ = provenance.PINS[frontend]
    binding = provenance.bind(frontend, runs[frontend], field,
                              sources[core_name], sources[wrapper_name])
    assert binding is not None
    request = Request(binding.logical_path, binding.source_digest, time,
                      phase, binding.index, 8)
    if frontend == "verilator":
        capture = FstCapture(paths[frontend], ROOT / "tests/fixtures/m2_parity_verilator.fst",
                             SV, FST, VCD)
        return request, binding, "fst", capture
    capture = GhwCapture(paths[frontend], ROOT / "tests/fixtures/m2_parity_ghdl.ghw",
                         VHDL, GHW, HIERARCHY, TIMED, GHW_ARGV)
    return request, binding, "ghw", capture


def live(request, binding, bits, **changes):
    candidate = Candidate("live", request.source_digest, binding.live_path,
                          request.time_ps, request.phase, binding.index, 8, bits,
                          phase_verified=True)
    return replace(candidate, **changes)


@pytest.mark.parametrize("frontend", ("verilator", "ghdl"))
@pytest.mark.parametrize("time", (5000, 15000))
def test_pinned_values_and_exact_phase_fallback(evidence, frontend, time):
    fields = provenance.FIELDS[frontend]
    for field, bits, live_bits in zip(fields, EXPECTED[frontend, time], LIVE_BITS[frontend, time]):
        request, binding, fmt, capture = case(evidence, frontend, field, time)
        settled = observe(request, binding, capture_format=fmt, capture=capture)
        assert settled.reader_reason is None
        assert (settled.selection.selected_source, settled.selection.bits,
                settled.selection.known_mask) == (
                    "waveform", bits, "00000000" if field == "sentinel" else "11111111")
        readonly = replace(request, phase="ReadOnly")
        wave_only = observe(readonly, binding, capture_format=fmt, capture=capture)
        assert wave_only.selection.selected_source == "unresolved"
        assert wave_only.selection.bits is None
        assert [(r.source, r.reason) for r in wave_only.selection.rejected] == [
            ("waveform", "phase_mismatch")]
        selected = observe(readonly, binding, capture_format=fmt, capture=capture,
                           live_candidate=live(readonly, binding, live_bits))
        assert selected.reader_reason is None
        assert (selected.selection.selected_source, selected.selection.bits,
                selected.selection.known_mask) == (
                    "live", live_bits, "00000000" if field == "sentinel" else "11111111")
        assert [(r.source, r.reason) for r in selected.selection.rejected] == [
            ("waveform", "phase_mismatch")]


def test_reader_failure_and_verified_live_are_separate(evidence):
    request, binding, fmt, capture = case(evidence, "verilator", phase="ReadOnly")
    bad = replace(capture, vcd_sha256="0" * 64)
    result = observe(request, binding, capture_format=fmt, capture=bad,
                     live_candidate=live(request, binding, "00000000"))
    assert result.reader_reason == "unsupported_conversion"
    assert (result.selection.selected_source, result.selection.bits) == ("live", "00000000")
    absent = observe(request, binding, capture_format=fmt, capture=bad,
                     live_candidate=live(request, binding, None, visible=False))
    assert absent.reader_reason == "unsupported_conversion"
    assert (absent.selection.selected_source, absent.selection.bits) == ("unresolved", None)
    assert [(r.source, r.reason) for r in absent.selection.rejected] == [("live", "missing_handle")]
    bad_live = observe(request, binding, capture_format=fmt, capture=bad,
                       live_candidate=live(request, binding, "00000000", phase_verified=False))
    assert bad_live.reader_reason == "unsupported_conversion"
    assert [(r.source, r.reason) for r in bad_live.selection.rejected] == [
        ("live", "phase_unverified")]


@pytest.mark.parametrize("mutation,reason", (
    ({"phase_verified": False}, "phase_unverified"),
    ({"observed_path": "other"}, "path_mismatch"),
    ({"index": 1}, "index_mismatch"),
    ({"source_digest": "0" * 64}, "source_mismatch"),
))
def test_bad_live_evidence_never_falls_back(evidence, mutation, reason):
    request, binding, fmt, capture = case(evidence, "verilator", phase="ReadOnly")
    result = observe(request, binding, capture_format=fmt, capture=capture,
                     live_candidate=live(request, binding, "00000000", **mutation))
    assert (result.selection.selected_source, result.selection.bits) == ("unresolved", None)
    assert [(r.source, r.reason) for r in result.selection.rejected] == [
        ("waveform", "phase_mismatch"), ("live", reason)]


def test_claimed_same_phase_conflict_is_unresolved(evidence):
    request, binding, fmt, capture = case(evidence, "verilator")
    result = observe(request, binding, capture_format=fmt, capture=capture,
                     live_candidate=live(request, binding, "11111111"))
    assert result.selection.selected_source == "unresolved"
    assert result.selection.bits is None
    assert [(r.source, r.reason) for r in result.selection.rejected] == [
        ("waveform", "value_conflict"), ("live", "value_conflict")]


def test_format_and_metadata_fail_closed(evidence):
    request, binding, fmt, capture = case(evidence, "verilator", phase="ReadOnly")
    for chosen_format, chosen_capture, reason in (
        (None, None, "missing_capture"),
        ("nvc", capture, "unsupported_format"),
        ("ghw", capture, "capture_format_mismatch"),
        ("fst", None, "missing_capture_metadata"),
        ("fst", replace(capture, vcd_sha256=""), "missing_capture_metadata"),
    ):
        result = observe(request, binding, capture_format=chosen_format,
                         capture=chosen_capture, live_candidate=live(request, binding, "00000000"))
        assert result.reader_reason == reason
        assert (result.selection.selected_source, result.selection.bits) == ("unresolved", None)
        assert [(r.source, r.reason) for r in result.selection.rejected] == [
            ("unresolved", "no_candidate")]


def test_reader_pin_time_and_binding_failures(evidence):
    request, binding, fmt, capture = case(evidence, "ghdl")
    bad_pin = observe(request, binding, capture_format=fmt,
                      capture=replace(capture, timed_sha256="0" * 64))
    assert bad_pin.reader_reason == "timed_hash_mismatch"
    assert bad_pin.selection.selected_source == "unresolved"
    wrong_source = observe(request, binding, capture_format=fmt,
                           capture=replace(capture, source_sha256="0" * 64))
    assert wrong_source.reader_reason == "invalid_pin"
    assert wrong_source.selection.bits is None
    no_time = observe(request, binding, capture_format=fmt,
                      capture=replace(capture, run_argv=("/usr/bin/ghdl", "-r", "processorci_top", "--wave=trace.ghw")))
    assert no_time.reader_reason == "time_unit_absent"
    assert no_time.selection.bits is None
    unverified = observe(request, replace(binding, source_verified=False),
                         capture_format=fmt, capture=capture,
                         live_candidate=live(request, binding, "00000000"))
    assert unverified.reader_reason == "unverified_binding"
    assert unverified.selection.selected_source == "unresolved"


def test_malformed_reader_result_never_becomes_a_value(evidence, monkeypatch):
    request, binding, fmt, capture = case(evidence, "verilator")
    monkeypatch.setattr(fst_observation_reader, "read_observation",
                        lambda *args: fst_observation_reader.ReaderResult(None, None))
    result = observe(request, binding, capture_format=fmt, capture=capture)
    assert result.reader_reason == "malformed_reader_output"
    assert (result.selection.selected_source, result.selection.bits,
            result.selection.known_mask) == ("unresolved", None, None)
    malformed = fst_observation_reader.ReaderResult(
        Candidate("waveform", request.source_digest, binding.waveform_path,
                  request.time_ps, "ReadOnly", request.index, 8, "00000000",
                  phase_verified=True), None)
    monkeypatch.setattr(fst_observation_reader, "read_observation", lambda *args: malformed)
    assert observe(request, binding, capture_format=fmt,
                   capture=capture).reader_reason == "malformed_reader_output"
