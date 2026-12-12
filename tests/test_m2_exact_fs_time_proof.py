"""Exact physical-time selection using the pinned NVC VCD, without decoding FST."""

from dataclasses import asdict, replace
import hashlib
from pathlib import Path
import re

import pytest

from src.observation_contract import Candidate, Request, select_observation
from test_m2_nvc_binding_provenance import (
    EXCERPT, SOURCE_PIN, TRACE, TRACE_PIN, VCD_PIN, WRAPPER_PIN,
    bind, excerpt_ok, literals, load_excerpt, parse_declarations, trace_ok,
)
from test_observation_contract import ROWS, case


VCD = Path(__file__).resolve().parent / "fixtures/m2_parity_nvc_live.vcd"
ORACLE = {
    5000: {"internal_word": "00000000", "words[0]": "00000000",
           "words[1]": "01010101", "sentinel": "UUUUUUUU"},
    15000: {"internal_word": "10100011", "words[0]": "10100011",
            "words[1]": "01011100", "sentinel": "UUUUUUUU"},
}


@pytest.fixture(scope="module")
def pinned():
    raw = VCD.read_bytes()
    assert (len(raw), hashlib.sha256(raw).hexdigest()) == (877, VCD_PIN)
    text = raw.decode("ascii")
    assert re.findall(r"\$timescale\s+(\d+)\s*(fs|ps|ns)\s+\$end", text) == [("1", "fs")]
    assert re.findall(r"^#(\d+)$", text, re.M) == ["0", "5000000", "10000000", "15000000"]
    assert (len(TRACE.read_bytes()), hashlib.sha256(TRACE.read_bytes()).hexdigest()) == (498, TRACE_PIN)
    core, wrapper = literals()
    assert (hashlib.sha256(core).hexdigest(), hashlib.sha256(wrapper).hexdigest()) == (SOURCE_PIN, WRAPPER_PIN)
    run = load_excerpt(EXCERPT.read_bytes())
    assert excerpt_ok(run)
    declarations = parse_declarations(raw)
    assert trace_ok(declarations)
    # These are fixture-specific checks, not a waveform decoder or phase proof.
    sections = dict((int(tick), body) for tick, body in
                    re.findall(r"^#(\d+)\n(.*?)(?=^#|\Z)", text, re.M | re.S))
    assert "bUUUUUUUU )" in sections[0]
    assert all("b" + bits + " " + ident in sections[tick]
               for tick, fields in ((5000000, ("00000000 &", "00000000 '", "01010101 (")),
                                    (15000000, ("10100011 &", "10100011 '", "01011100 (")))
               for bits, ident in (field.split(" ", 1) for field in fields))
    return core, wrapper, run, declarations


def fs_case(pinned, field="internal_word", time_ps=5000):
    binding = bind(field, time_ps, *pinned)
    assert binding is not None
    request = Request(binding.logical_path, SOURCE_PIN, time_ps,
                      "settled-at-timestamp", binding.index, binding.width)
    candidate = Candidate("waveform", SOURCE_PIN, binding.waveform_path,
                          time_ps, "settled-at-timestamp", binding.index, 8,
                          ORACLE[time_ps][field], phase_verified=True,
                          element_ids=binding.waveform_element_ids,
                          time_ticks=time_ps * 1000, time_unit_fs_proofs=(1,))
    return request, binding, candidate


@pytest.mark.parametrize("field", tuple(ORACLE[5000]))
@pytest.mark.parametrize("time_ps", (5000, 15000))
def test_pinned_synthetic_fs_candidate(pinned, field, time_ps):
    request, binding, candidate = fs_case(pinned, field, time_ps)
    result = select_observation(request, binding, (candidate,))
    assert (result.selected_source, result.bits, result.known_mask) == (
        "waveform", ORACLE[time_ps][field],
        "00000000" if field == "sentinel" else "11111111")
    readonly = select_observation(replace(request, phase="ReadOnly"), binding, (candidate,))
    assert readonly.selected_source == "unresolved"
    assert [(r.source, r.reason) for r in readonly.rejected] == [("waveform", "phase_mismatch")]


@pytest.mark.parametrize("change,reason", (
    ({"time_unit_fs_proofs": ()}, "time_unit_absent"),
    ({"time_unit_ps_proofs": (1,)}, "time_unit_conflict"),
    ({"time_unit_fs_proofs": (1, 1)}, "time_unit_conflict"),
    ({"time_unit_fs_proofs": []}, "time_unit_conflict"),
    ({"time_unit_fs_proofs": 1}, "time_unit_conflict"),
    ({"time_unit_fs_proofs": (0,)}, "time_unit_conflict"),
    ({"time_unit_fs_proofs": (-1,)}, "time_unit_conflict"),
    ({"time_unit_fs_proofs": (True,)}, "time_unit_conflict"),
    ({"time_unit_fs_proofs": (1.0,)}, "time_unit_conflict"),
    ({"time_unit_fs_proofs": ("1",)}, "time_unit_conflict"),
    ({"time_ticks": 5000001}, "time_mismatch"),
    ({"time_ticks": 5000000, "time_unit_fs_proofs": (3,)}, "time_mismatch"),
    ({"time_ticks": -1}, "time_mismatch"),
    ({"time_ticks": None}, "time_mismatch"),
    ({"time_ticks": True}, "time_mismatch"),
    ({"time_ticks": 5000000.0}, "time_mismatch"),
    ({"time_ticks": "5000000"}, "time_mismatch"),
    ({"time_ps": 15000}, "time_mismatch"),
    ({"time_unit_fs_proofs": (), "time_unit_ps_proofs": (1,)}, "time_mismatch"),
    ({"time_unit_fs_proofs": (), "time_unit_ps_proofs": []}, "time_unit_conflict"),
    ({"time_unit_fs_proofs": (), "time_unit_ps_proofs": (1, 1)}, "time_unit_conflict"),
    ({"time_unit_fs_proofs": (), "time_unit_ps_proofs": (0,)}, "time_unit_conflict"),
    ({"time_unit_fs_proofs": (), "time_unit_ps_proofs": (-1,)}, "time_unit_conflict"),
    ({"time_unit_fs_proofs": (), "time_unit_ps_proofs": (True,)}, "time_unit_conflict"),
    ({"time_unit_fs_proofs": (), "time_unit_ps_proofs": (1.0,)}, "time_unit_conflict"),
    ({"time_unit_fs_proofs": (), "time_unit_ps_proofs": ("1",)}, "time_unit_conflict"),
))
def test_bad_units_and_ticks_fail_closed(pinned, change, reason):
    request, binding, candidate = fs_case(pinned)
    result = select_observation(request, binding, (replace(candidate, **change),))
    assert result.selected_source == "unresolved"
    assert [(r.source, r.reason) for r in result.rejected] == [("waveform", reason)]


@pytest.mark.parametrize("row", ROWS)
def test_legacy_ps_and_live_outcomes(row):
    request, binding, wave, live = case(row)
    assert wave.time_unit_fs_proofs == live.time_unit_fs_proofs == ()
    settled = select_observation(request, binding, (wave, live))
    assert (settled.selected_source, settled.bits, settled.rejected[0].reason) == (
        "waveform", wave.bits, "phase_mismatch")
    readonly = select_observation(replace(request, phase="ReadOnly"), binding, (wave, live))
    assert (readonly.selected_source, readonly.bits, readonly.rejected[0].reason) == (
        "live", live.bits, "phase_mismatch")
    assert "time_unit_fs_proofs" in asdict(wave)
    assert asdict(wave)["time_unit_fs_proofs"] == ()


def test_zero_tick_is_nonnegative():
    request, binding, wave, _ = case(time_ps=5000)
    request = replace(request, time_ps=0)
    wave = replace(wave, time_ps=0, time_ticks=0)
    assert select_observation(request, binding, (wave,)).selected_source == "waveform"
