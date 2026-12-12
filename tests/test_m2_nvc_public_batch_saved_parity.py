"""Pinned, same-run NVC public batch log versus saved trace; source only."""

from dataclasses import replace
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

import pytest

from src.fst_observation_reader import parse_vcd, read_observation
from src.observation_contract import Binding, Candidate, Request, select_observation
from test_m2_nvc_binding_provenance import (
    CONFIG_PIN, CONVERTER_PIN, EXCERPT_PIN, SOURCE_PIN, TRACE_PIN,
    WRAPPER_PIN, VCD_PIN as OLD_VCD_PIN, digest, literals,
    parse_declarations, source_ok, trace_ok, SELECTED,
)

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "tests/fixtures"
PINS = {
    "m2_nvc_public_batch_trace.fst": (504, "e2f551a18d17a0c28266c2963f78f2efd691fbbbc7c08b5831e8b172a7cd9340"),
    "m2_nvc_public_batch_trace.vcd": (877, "1f6bb2ff4b8d53f78790879aee886c5de2c60b53d67b90b3a376ca56bbf09e43"),
    "m2_nvc_public_batch_checkpoint.json": (8214, "244936fda464161bff8b545c4ef6aaa265420be2acea386120e2048169e627fa"),
    "m2_nvc_public_batch_run.log": (7634, "3432dbc6bdbff69ab3a9a5185f0b6632315951ed119b5386a8246ef36537adf4"),
    "m2_nvc_public_batch_cocotb.xml": (831, "0e2b75a7ec020a12cd0dbe72f0ac089f30d60166b6ae3f03e245923c4693a8d0"),
}
NVC_PIN = "d3aa823ab66419f6a962c51a4a06f9e061f4800db104ff479ccd6d38e2567ea0"
CASE_PIN = "3b1a04bb43df5342406fe86f9a240f7742118904d12984f94eb410d142679af5"
MAKE_PIN = "806bef6019b6891bffa05bed60d1d82bea8f57db1c2b34f892c3aa9540c25aff"
TIMES = (5000, 15000)
EXPECTED = {5000: ("00000000", "00000000", "01010101", "UUUUUUUU"),
            15000: ("10100011", "10100011", "01011100", "UUUUUUUU")}
FIELDS = tuple(SELECTED)


def unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate key: {key}")
        out[key] = value
    return out


def decode(data):
    return json.loads(data, object_pairs_hook=unique)


def live_rows(log):
    rows = []
    for line in log.decode().splitlines():
        if "M2_NVC_BATCH_JSON=" not in line:
            continue
        match = re.fullmatch(r"\s*(5|15)\.00ns INFO\s+cocotb\.processorci_top\s+M2_NVC_BATCH_JSON=(\{.*\})", line)
        assert match, "unattributed live row"
        row = decode(match[2])
        assert row.get("time_ps") == int(match[1]) * 1000, "log time mismatch"
        rows.append(row)
    assert len(rows) == 2 and [row["time_ps"] for row in rows] == list(TIMES), "missing, extra, or duplicate live row"
    return rows


def validate_report(report, log, xml):
    assert set(report) == {"command", "duration_seconds", "returncode", "tool_versions", "tool_sha256",
                           "source_provenance", "frontend_argv", "hashes", "makefile_sha256",
                           "log_sha256", "xml_sha256", "xml", "trace", "live", "ports"}
    assert report["returncode"] == 0 and report["duration_seconds"] > 0
    assert report["tool_versions"] == {"nvc": "nvc 1.23.1 (Using LLVM 23.1.5)",
                                        "cocotb_config": "2.1.0", "cocotb_python": "2.1.0"}
    assert report["tool_sha256"] == {"nvc": NVC_PIN, "fst2vcd": CONVERTER_PIN}
    assert report["hashes"] == {"source": SOURCE_PIN, "wrapper": WRAPPER_PIN,
                                "config": CONFIG_PIN, "case": CASE_PIN}
    assert report["source_provenance"] == {
        "excerpt": {"bytes": 2502, "sha256": EXCERPT_PIN},
        "committed_fst": {"bytes": 498, "sha256": TRACE_PIN},
        "converted_vcd": {"bytes": 877, "sha256": OLD_VCD_PIN}}
    assert report["makefile_sha256"] == MAKE_PIN
    assert report["log_sha256"] == digest(log) == PINS["m2_nvc_public_batch_run.log"][1]
    assert report["xml_sha256"] == digest(xml) == PINS["m2_nvc_public_batch_cocotb.xml"][1]
    assert report["trace"] == {"bytes": 504, "sha256": PINS["m2_nvc_public_batch_trace.fst"][1]}
    command = report["command"]
    assert len(command) == 9 and command[:3] == ["make", "-j1", "-f"]
    assert command[5:8] == ["SIM_ARGS=--format=fst --wave=trace.fst --dump-arrays=2",
                             "COCOTB_HDL_TIMEUNIT=1ns", "COCOTB_HDL_TIMEPRECISION=1ps"]
    assert command[3].endswith("/scratch/Makefile") and command[4] == "regression" and command[3].startswith("/tmp/m2-nvc-read-batch-checkpoint/")
    assert command[8] == "COCOTB_RESULTS_FILE=" + str(Path(command[3]).with_name("cocotb.xml"))
    assert report["frontend_argv"] == [
        ["--version"],
        ["--std=2008", "--work=work:sim_build/work", "-L", "sim_build", "-a",
         str(Path(command[3]).parent.parent / "parity_core.vhd"), "--preserve-case"],
        ["--std=2008", "--work=work:sim_build/work", "-L", "sim_build", "-a",
         str(Path(command[3]).parent.parent / "wrappers/parity_wrapper.vhdl"), "--preserve-case"],
        ["--std=2008", "--work=work:sim_build/work", "-L", "sim_build", "-e", "processorci_top",
         "--no-save", "-r", "--load", "/tmp/hdl4b-cocotb-2.1/lib/python3.13/site-packages/cocotb/libs/libcocotbvhpi_nvc.so",
         "--format=fst", "--wave=trace.fst", "--dump-arrays=2"]]
    root = ET.fromstring(xml)
    suites = root.findall("testsuite")
    assert len(suites) == 1 and suites[0].get("name") == "m2_parity"
    suite = suites[0]
    assert report["xml"] == {key: suite.get(key) for key in ("tests", "failures", "errors", "skipped")}
    assert report["xml"] == {"tests": "1", "failures": "0", "errors": "0", "skipped": "0"}
    cases = suite.findall("testcase")
    assert len(cases) == 1 and cases[0].get("classname") == "m2_parity" and cases[0].get("name") == "observe"
    rows = live_rows(log)
    assert rows == report["live"], "raw log differs from checkpoint live rows"
    return rows


def binding(field, declarations, core, wrapper):
    assert source_ok(core, wrapper) and trace_ok(declarations)
    index = int(field[6]) if field.startswith("words[") else None
    logical = f"u_core.{field}"
    return Binding(logical, SOURCE_PIN, index, 8, f"processorci_top.{logical}",
                   f"processorci_top.u_core.{field}[7:0]", (SELECTED[field],), True)


def live_candidate(row, field, binding_):
    assert set(row) == {"time_ps", "fields"} and row["time_ps"] in TIMES
    assert type(row["time_ps"]) is int and set(row["fields"]) == set(FIELDS)
    item = row["fields"][field]
    assert set(item) == {"candidate", "reason"} and item["reason"] is None
    raw = item["candidate"]
    assert set(raw) == {"source", "source_digest", "observed_path", "time_ps", "phase", "index",
                        "width", "bits", "visible", "phase_verified", "element_ids", "time_unit_ps_proofs", "time_ticks"}
    assert raw["source"] == "live" and raw["source_digest"] == SOURCE_PIN
    assert raw["observed_path"] == binding_.live_path and raw["time_ps"] == row["time_ps"]
    assert raw["phase"] == "ReadOnly" and raw["index"] == binding_.index and raw["width"] == 8
    assert raw["visible"] is True and raw["phase_verified"] is True
    assert raw["element_ids"] == [] and raw["time_unit_ps_proofs"] == [] and raw["time_ticks"] is None
    assert isinstance(raw["bits"], str) and re.fullmatch(r"[01U]{8}", raw["bits"])
    return Candidate(**{**raw, "element_ids": (), "time_unit_ps_proofs": ()})


@pytest.fixture(scope="module")
def evidence():
    data = {name: (FIX / name).read_bytes() for name in PINS}
    for name, (size, sha) in PINS.items():
        assert (len(data[name]), digest(data[name])) == (size, sha), f"changed {name} pin"
    assert digest(Path("/usr/bin/fst2vcd").read_bytes()) == CONVERTER_PIN
    assert digest(Path("/usr/bin/nvc").read_bytes()) == NVC_PIN
    core, wrapper = literals()
    assert source_ok(core, wrapper)
    report = decode(data["m2_nvc_public_batch_checkpoint.json"])
    rows = validate_report(report, data["m2_nvc_public_batch_run.log"], data["m2_nvc_public_batch_cocotb.xml"])
    vcd = data["m2_nvc_public_batch_trace.vcd"]
    declarations = parse_declarations(vcd)
    assert trace_ok(declarations)
    for field, ident in SELECTED.items():
        path = f"processorci_top.u_core.{field}[7:0]"
        assert [d for d in declarations if d[0] == path] == [(path, ident, 8)]
        assert [d for d in declarations if d[1] == ident] == [(path, ident, 8)]
    return data, rows, declarations, core, wrapper


@pytest.mark.parametrize("time", TIMES)
@pytest.mark.parametrize("field", FIELDS)
def test_same_run_saved_values_and_masks(evidence, field, time):
    data, rows, declarations, core, wrapper = evidence
    bind = binding(field, declarations, core, wrapper)
    wave_request = Request(bind.logical_path, SOURCE_PIN, time, "settled-at-timestamp", bind.index, 8)
    read = parse_vcd(data["m2_nvc_public_batch_trace.vcd"], wave_request, bind)
    assert read.reason is None and read.candidate is not None
    wave = read.candidate
    assert (wave.source, wave.source_digest, wave.observed_path, wave.element_ids, wave.index,
            wave.width, wave.phase, wave.phase_verified, wave.time_ps, wave.time_ticks,
            wave.time_unit_fs_proofs, wave.time_unit_ps_proofs) == (
                "waveform", SOURCE_PIN, bind.waveform_path, (SELECTED[field],), bind.index,
                8, "settled-at-timestamp", True, time, time * 1000, (1,), ())
    wave_selected = select_observation(wave_request, bind, (wave,))
    live = live_candidate(rows[TIMES.index(time)], field, bind)
    live_request = replace(wave_request, phase="ReadOnly")
    live_selected = select_observation(live_request, bind, (live,))
    assert wave_selected.selected_source == "waveform" and not wave_selected.rejected
    assert live_selected.selected_source == "live" and not live_selected.rejected
    mask = "00000000" if field == "sentinel" else "11111111"
    assert (wave_selected.bits, wave_selected.known_mask) == (EXPECTED[time][FIELDS.index(field)], mask)
    assert (live_selected.bits, live_selected.known_mask) == (wave_selected.bits, wave_selected.known_mask)
    phase_reject = select_observation(live_request, bind, (wave,))
    assert phase_reject.selected_source == "unresolved"
    assert [(r.source, r.reason) for r in phase_reject.rejected] == [("waveform", "phase_mismatch")]


def test_one_bounded_same_run_fst_conversion(evidence, tmp_path):
    data, _, declarations, core, wrapper = evidence
    bind = binding("sentinel", declarations, core, wrapper)
    request = Request(bind.logical_path, SOURCE_PIN, 15000, "settled-at-timestamp", None, 8)
    source = tmp_path / "parity_core.vhd"
    source.write_bytes(core)
    read = read_observation(request, bind, source, FIX / "m2_nvc_public_batch_trace.fst",
                            SOURCE_PIN, PINS["m2_nvc_public_batch_trace.fst"][1],
                            PINS["m2_nvc_public_batch_trace.vcd"][1])
    assert read.reason is None and read.candidate is not None
    assert read.candidate.bits == "UUUUUUUU"
    assert select_observation(request, bind, (read.candidate,)).known_mask == "00000000"


@pytest.mark.parametrize("name", tuple(PINS))
def test_changed_raw_fixture_pin_rejected(evidence, name):
    raw = evidence[0][name] + b"x"
    assert (len(raw), digest(raw)) != PINS[name]


@pytest.mark.parametrize("change,reason", [
    ("id", "identifier_mismatch"), ("path", "missing_path"),
    ("index", "index_mismatch"), ("width", "width_mismatch"),
    ("event", "ambiguous_events")])
def test_changed_vcd_fails_closed(evidence, change, reason):
    data, _, declarations, core, wrapper = evidence
    bind = binding("words[0]", declarations, core, wrapper)
    request = Request(bind.logical_path, SOURCE_PIN, 5000, "settled-at-timestamp", 0, 8)
    vcd = data["m2_nvc_public_batch_trace.vcd"]
    if change == "id":
        vcd = vcd.replace(b"8 ' words[0]", b"8 ? words[0]", 1)
    elif change == "path":
        vcd = vcd.replace(b"words[0][7:0]", b"other[0][7:0]", 1)
    elif change == "index":
        request = replace(request, index=1)
    elif change == "width":
        vcd = vcd.replace(b"8 ' words[0]", b"7 ' words[0]", 1)
    else:
        vcd = vcd.replace(b"b00000000 '\n", b"b00000000 '\nb00000000 '\n", 1)
    read = parse_vcd(vcd, request, bind)
    assert read.candidate is None and read.reason == reason
    assert select_observation(request, bind, ()).rejected[0].reason == "no_candidate"


@pytest.mark.parametrize("change,reason", [
    ("bits", "invalid_bits"), ("mask", "width_mismatch"), ("time", "time_mismatch"),
    ("phase", "phase_mismatch"), ("path", "path_mismatch"), ("index", "index_mismatch"),
    ("width", "width_mismatch"), ("source", "source_mismatch")])
def test_changed_live_candidate_fails_closed(evidence, change, reason):
    _, rows, declarations, core, wrapper = evidence
    bind = binding("words[0]", declarations, core, wrapper)
    live = live_candidate(rows[0], "words[0]", bind)
    req = Request(bind.logical_path, SOURCE_PIN, 5000, "ReadOnly", 0, 8)
    changes = {"bits": {"bits": "0000000?"}, "mask": {"bits": "0000000U"},
               "time": {"time_ps": 15000}, "phase": {"phase": "settled-at-timestamp"},
               "path": {"observed_path": bind.waveform_path}, "index": {"index": 1},
               "width": {"width": 7}, "source": {"source_digest": "0" * 64}}
    altered = replace(live, **changes[change])
    selected = select_observation(req, bind, (altered,))
    if change == "mask":
        assert selected.selected_source == "live" and selected.known_mask != "11111111"
    else:
        assert selected.selected_source == "unresolved" and selected.rejected[0].reason == reason


def test_changed_log_and_report_fail_closed(evidence):
    data, rows, *_ = evidence
    log = data["m2_nvc_public_batch_run.log"]
    line = next(line for line in log.splitlines(keepends=True) if b"M2_NVC_BATCH_JSON=" in line)
    with pytest.raises(AssertionError, match="live row"):
        live_rows(log + line)
    altered = log.replace(b'"time_ps": 5000}', b'"time_ps": 15000}', 1)
    with pytest.raises(AssertionError, match="log time mismatch"):
        live_rows(altered)
    report = decode(data["m2_nvc_public_batch_checkpoint.json"])
    report["hashes"]["source"] = "0" * 64
    with pytest.raises(AssertionError):
        validate_report(report, log, data["m2_nvc_public_batch_cocotb.xml"])
    assert rows == live_rows(log)


def test_wrong_fst_pin_fails_before_conversion(evidence, tmp_path):
    _, _, declarations, core, wrapper = evidence
    bind = binding("sentinel", declarations, core, wrapper)
    req = Request(bind.logical_path, SOURCE_PIN, 15000, "settled-at-timestamp", None, 8)
    source = tmp_path / "parity_core.vhd"
    source.write_bytes(core)
    changed = tmp_path / "changed.fst"
    changed.write_bytes((FIX / "m2_nvc_public_batch_trace.fst").read_bytes() + b"x")
    read = read_observation(req, bind, source, changed, SOURCE_PIN,
                            PINS["m2_nvc_public_batch_trace.fst"][1],
                            PINS["m2_nvc_public_batch_trace.vcd"][1])
    assert read.reason == "fst_hash_mismatch" and read.candidate is None
    assert select_observation(req, bind, ()).rejected[0].reason == "no_candidate"


def test_changed_valid_live_bit_breaks_parity(evidence):
    data, rows, declarations, core, wrapper = evidence
    bind = binding("words[0]", declarations, core, wrapper)
    request = Request(bind.logical_path, SOURCE_PIN, 5000, "settled-at-timestamp", 0, 8)
    wave = parse_vcd(data["m2_nvc_public_batch_trace.vcd"], request, bind).candidate
    assert wave is not None
    live = live_candidate(rows[0], "words[0]", bind)
    changed = replace(live, bits="00000001")
    selected = select_observation(replace(request, phase="ReadOnly"), bind, (changed,))
    assert selected.selected_source == "live"
    assert (selected.bits, selected.known_mask) != (wave.bits, "11111111")


@pytest.mark.parametrize("change", ("missing_field", "extra_field", "bad_bits", "unknown_mask",
                                    "time", "phase", "path", "index", "width", "source"))
def test_changed_raw_live_row_rejected(evidence, change):
    import copy
    _, rows, declarations, core, wrapper = evidence
    row = copy.deepcopy(rows[0])
    bind = binding("words[0]", declarations, core, wrapper)
    raw = row["fields"]["words[0]"]["candidate"]
    if change == "missing_field":
        del row["fields"]["sentinel"]
    elif change == "extra_field":
        row["fields"]["other"] = copy.deepcopy(row["fields"]["sentinel"])
    elif change == "bad_bits":
        raw["bits"] = "0000000?"
    elif change == "unknown_mask":
        raw["bits"] = "0000000U"
    elif change == "time":
        raw["time_ps"] = 15000
    elif change == "phase":
        raw["phase"] = "settled-at-timestamp"
    elif change == "path":
        raw["observed_path"] = "processorci_top.other.words[0]"
    elif change == "index":
        raw["index"] = 1
    elif change == "width":
        raw["width"] = 7
    else:
        raw["source_digest"] = "0" * 64
    if change == "unknown_mask":
        candidate = live_candidate(row, "words[0]", bind)
        request = Request(bind.logical_path, SOURCE_PIN, 5000, "ReadOnly", 0, 8)
        assert select_observation(request, bind, (candidate,)).known_mask != "11111111"
    else:
        with pytest.raises(AssertionError):
            live_candidate(row, "words[0]", bind)
