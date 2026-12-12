"""Pure routing tests using the finite reader profile shapes and saved Pico evidence."""

from dataclasses import replace
import json
from pathlib import Path

import pytest

from src import fst_observation_reader, ghw_observation_reader
from src.observation_backend_policy import route_observation
from src.observation_contract import Binding, Candidate, Request
from src.observation_provider import FstCapture, GhwCapture


SV = "c5ae5537ca8eebc339b1058ccc6719a87efe3c02a5c64b3d386e3b2fbd510baf"
VHDL = "34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0"
NVC = VHDL  # The pinned NVC and GHDL runs use the same source bytes.
ROWS = (
    ("Verilator", SV, "processorci_top.u_core.internal_word", ("-",), "00000000"),
    ("GHDL", VHDL, "/processorci_top/u_core/sentinel", tuple(f"#{i}" for i in range(43, 51)), "UUUUUUUU"),
    ("NVC", NVC, "processorci_top.u_core.internal_word[7:0]", ("&",), "00000000"),
)


def case(row):
    simulator, digest, wave_path, ids, bits = row
    request = Request("u_core.sentinel" if simulator == "GHDL" else "u_core.internal_word",
                      digest, 5000, "settled-at-timestamp", None, 8)
    binding = Binding(request.logical_path, digest, None, 8,
                      "processorci_top.u_core." + request.logical_path.rsplit(".", 1)[-1],
                      wave_path, ids, True)
    wave = Candidate("waveform", digest, wave_path, 5000, request.phase, None, 8, bits,
                     phase_verified=True, element_ids=ids,
                     time_unit_ps_proofs=(1,), time_ticks=5000)
    capture = (GhwCapture(Path("source"), Path("trace"), digest, "a" * 64,
                          "b" * 64, "c" * 64, ("ghdl", "-r", "--time-resolution=ps", "--wave=trace.ghw"))
               if simulator == "GHDL" else
               FstCapture(Path("source"), Path("trace"), digest, "a" * 64, "b" * 64))
    return request, binding, wave, capture


def live(request, binding, bits="00000000", **changes):
    value = Candidate("live", request.source_digest, binding.live_path, request.time_ps,
                      request.phase, request.index, request.width, bits, phase_verified=True)
    return replace(value, **changes)


@pytest.mark.parametrize("row", ROWS)
def test_explicit_settled_routes_preserve_normalized_fields(row, monkeypatch):
    request, binding, wave, capture = case(row)
    calls = []

    def fst(*args):
        calls.append("fst")
        return fst_observation_reader.ReaderResult(wave, None)

    def ghw(*args):
        calls.append("ghw")
        return ghw_observation_reader.ReaderResult(wave, None)

    monkeypatch.setattr(fst_observation_reader, "read_observation", fst)
    monkeypatch.setattr(ghw_observation_reader, "read_observation", ghw)
    routed = route_observation(request, binding, simulator=row[0], capture=capture)
    assert calls == (["ghw"] if row[0] == "GHDL" else ["fst"])
    assert (routed.selected_format, routed.selected_source, routed.reason) == (
        "ghw" if row[0] == "GHDL" else "fst", "waveform", None)
    assert (routed.selection.bits, routed.selection.known_mask,
            routed.selection.time_ps, routed.selection.phase, routed.selection.visibility) == (
                row[4], "00000000" if row[0] == "GHDL" else "11111111",
                5000, "settled-at-timestamp", "visible")
    if row[0] == "GHDL":
        assert routed.selection.bits == "UUUUUUUU"  # Unknown remains unknown.


def test_readonly_uses_only_separate_live_evidence(monkeypatch):
    request, binding, wave, capture = case(ROWS[0])
    request = replace(request, phase="ReadOnly")

    def forbidden(*args):
        pytest.fail("waveform reader called for ReadOnly")

    monkeypatch.setattr(fst_observation_reader, "read_observation", forbidden)
    chosen = route_observation(request, binding, simulator="Verilator", capture=capture,
                               live_candidate=live(request, binding))
    assert (chosen.selected_format, chosen.selected_source, chosen.reason) == (None, "live", None)
    assert chosen.selection.phase == "ReadOnly"
    absent = route_observation(request, binding, simulator="Verilator", capture=capture)
    assert (absent.selected_source, absent.reason, absent.selection.bits) == (
        "unresolved", "missing_live_candidate", None)
    assert absent.selection.rejected[0].reason == "no_candidate"
    # A waveform presented through the live parameter is never a live fallback.
    impostor = route_observation(request, binding, simulator="Verilator", live_candidate=wave)
    assert (impostor.selected_source, impostor.reason) == ("unresolved", "invalid_live_candidate")


def test_reader_failure_and_absent_capture_require_same_phase_live(monkeypatch):
    request, binding, _, capture = case(ROWS[0])
    monkeypatch.setattr(fst_observation_reader, "read_observation",
                        lambda *args: fst_observation_reader.ReaderResult(None, "missing_time"))
    failed = route_observation(request, binding, simulator="Verilator", capture=capture,
                               live_candidate=live(request, binding))
    assert (failed.selected_format, failed.selected_source, failed.reason) == (None, "live", "missing_time")
    absent = route_observation(request, binding, simulator="Verilator",
                               live_candidate=live(request, binding))
    assert (absent.selected_source, absent.reason) == ("live", "missing_capture_metadata")
    no_live = route_observation(request, binding, simulator="Verilator", capture=capture)
    assert (no_live.selected_source, no_live.reason) == ("unresolved", "missing_time")
    bad_live = route_observation(request, binding, simulator="Verilator", capture=capture,
                                 live_candidate=live(request, binding, phase_verified=False))
    assert (bad_live.reason, bad_live.selection.rejected[0].reason) == ("missing_time", "phase_unverified")


@pytest.mark.parametrize("change,reason", (
    ({"source_digest": "0" * 64}, "source_mismatch"),
    ({"observed_path": "decoy"}, "path_mismatch"),
    ({"index": 1}, "index_mismatch"),
    ({"width": 7}, "width_mismatch"),
    ({"time_ps": 5001}, "time_mismatch"),
    ({"phase": "ReadOnly"}, "phase_mismatch"),
    ({"phase_verified": False}, "phase_unverified"),
))
def test_live_fallback_rejects_mismatched_evidence(change, reason):
    request, binding, _, _ = case(ROWS[0])
    routed = route_observation(request, binding, simulator="Verilator",
                               live_candidate=live(request, binding, **change))
    assert (routed.selected_source, routed.reason) == ("unresolved", "missing_capture_metadata")
    assert routed.selection.rejected[0].reason == reason


def test_policy_gates_and_conflicting_reader_evidence(monkeypatch):
    request, binding, wave, capture = case(ROWS[0])
    monkeypatch.setattr(fst_observation_reader, "read_observation",
                        lambda *args: fst_observation_reader.ReaderResult(wave, None))
    conflict = route_observation(request, binding, simulator="Verilator", capture=capture,
                                 live_candidate=live(request, binding, "11111111"))
    assert conflict.selected_source == "unresolved" and conflict.reason == "conflicting_evidence"
    assert [r.reason for r in conflict.selection.rejected] == ["value_conflict", "value_conflict"]
    monkeypatch.setattr(fst_observation_reader, "read_observation",
                        lambda *args: fst_observation_reader.ReaderResult(
                            replace(wave, observed_path="decoy"), None))
    rejected = route_observation(request, binding, simulator="Verilator", capture=capture)
    assert (rejected.selected_source, rejected.reason) == ("unresolved", "contract_rejection")
    assert rejected.selection.rejected[0].reason == "path_mismatch"
    wrong_type = route_observation(request, binding, simulator="Verilator",
                                   capture=case(ROWS[1])[3], live_candidate=live(request, binding))
    assert (wrong_type.selected_source, wrong_type.reason) == ("unresolved", "capture_format_mismatch")
    for simulator, req, bound, expected in (
        ("Other", request, binding, "unknown_simulator"),
        ("Verilator", replace(request, phase="delta-1"), binding, "unsupported_phase"),
        ("Verilator", request, replace(binding, source_verified=False), "unverified_binding"),
        ("Verilator", replace(request, time_ps=-1), binding, "time_mismatch"),
        ("Verilator", replace(request, index=-1), replace(binding, index=-1), "index_mismatch"),
    ):
        result = route_observation(req, bound, simulator=simulator, capture=capture,
                                   live_candidate=live(request, binding))
        assert (result.selected_source, result.reason) == ("unresolved", expected)


def test_non_string_simulator_fails_closed():
    request, binding, _, capture = case(ROWS[0])
    for simulator in (None, [], {}):
        result = route_observation(request, binding, simulator=simulator, capture=capture)
        assert (result.selected_source, result.reason) == ("unresolved", "unknown_simulator")
        assert result.selection.bits is None


def test_saved_pico_live_candidate_is_address_input_only():
    path = Path(__file__).parent / "fixtures/m2_picorv32_normalized_fetch_live_excerpt.json"
    evidence = json.loads(path.read_text())
    row = next(item for item in evidence["consumer"] if item["normalized_address"] == 4)
    observation = next(item for item in evidence["live"] if item["address"] == 4)
    binding = Binding(**{**row["binding"], "waveform_element_ids": tuple(row["binding"]["waveform_element_ids"])})
    request = Request(**observation["request"])
    candidate = Candidate(**{**observation["candidate"], "element_ids": (),
                            "time_unit_ps_proofs": (), "time_unit_fs_proofs": ()})
    routed = route_observation(request, binding, simulator="Verilator", live_candidate=candidate)
    assert (routed.selected_source, routed.selected_format, routed.selection.phase) == ("live", None, "ReadOnly")
    assert int(routed.selection.bits, 2) == row["normalized_address"] == 4
    assert routed.selection.known_mask == "1" * 32
