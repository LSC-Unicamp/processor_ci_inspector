"""The accepted public read_batch run's saved waveform and attributed live values."""

from dataclasses import replace
import hashlib
import json
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET

import pytest

from src import fst_observation_reader as reader
from src.observation_contract import Binding, Candidate, Request
from src.observation_provider import FstCapture, observe

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/fixtures"
RAW = Path("/tmp/m2-picorv32-public-batch-f3r4mif1")
EXCERPT = FIXTURES / "m2_picorv32_public_read_batch_retry_excerpt.json"
FST = FIXTURES / "m2_picorv32_public_saved_fst.fst"
VCD = FIXTURES / "m2_picorv32_public_saved_fst.vcd"
LIVE = FIXTURES / "m2_picorv32_public_saved_fst_live.jsonl"
CORE = Path("/home/gabcro/Code/Processor_CI/RV-Bench/cores/picorv32/picorv32.v")
PATH = "processorci_top.Processor.mem_addr"
SOURCE = reader.PICO_SOURCE_SHA256
FST_HASH = reader.PICO_PUBLIC_FST_SHA256
VCD_HASH = reader.PICO_PUBLIC_VCD_SHA256
LIVE_HASH = "b94918de6d5849f9e8c053b52236e5deb0c6c03a5773fc2fd0d5084b9e117698"
EXCERPT_HASH = "c18abacd2dc5e5736c05f39ff33c99c70cd4b30158b0371dd0c6f4e01db77d90"
XML_HASH = "3cf44aed202322a660e62650333d662433d939cb8335d63c9bb89cdd44398e51"
BITS = {34002: "0" * 32, 52005: "0" * 29 + "100"}


def checked(path, size, digest):
    raw = path.read_bytes()
    assert len(raw) == size
    assert hashlib.sha256(raw).hexdigest() == digest
    return raw


def binding():
    return Binding("Processor.mem_addr", SOURCE, None, 32, PATH, PATH, ("D",), True)


def request(time, phase="settled-at-timestamp"):
    return Request("Processor.mem_addr", SOURCE, time, phase, None, 32)


def evidence():
    excerpt = json.loads(checked(EXCERPT, EXCERPT.stat().st_size, EXCERPT_HASH))
    raw = checked(VCD, 20520, VCD_HASH)
    checked(FST, 4185, FST_HASH)
    live = checked(LIVE, 5071, LIVE_HASH)
    rows = [json.loads(line) for line in live.splitlines()]
    return excerpt, raw, rows


def selected_events(vcd):
    """Inspect the declaration and raw event order independently of the reader."""
    lines = vcd.decode("ascii").splitlines()
    assert len(re.findall(rb"\$timescale\s+1ps\s+\$end", vcd)) == 1
    assert len(re.findall(rb"\$timescale\b", vcd)) == 1
    scopes, declarations, tick, events = [], [], None, []
    for line in lines:
        fields = line.split()
        if fields[:1] == ["$scope"]:
            scopes.append(fields[2])
        elif fields[:1] == ["$upscope"]:
            scopes.pop()
        elif fields[:1] == ["$var"]:
            declarations.append((".".join((*scopes, fields[4])), fields[2], fields[3], fields[5]))
        elif line.startswith("#"):
            tick = int(line[1:])
        elif line.startswith("b") and fields[-1:] == ["D"]:
            events.append((tick, fields[0][1:]))
    assert [row for row in declarations if row[0] == PATH] == [(PATH, "32", "D", "[31:0]")]
    assert sum(row[2] == "D" for row in declarations) == 1
    assert events == [(0, BITS[34002]), (46005, BITS[52005])]
    for time, bits in BITS.items():
        assert [value for tick, value in events if tick <= time][-1] == bits
    return events


def test_run_pins_and_independent_live_records():
    excerpt, vcd, rows = evidence()
    assert excerpt["scratch_root"] == str(RAW)
    assert excerpt["result"] == {"exit_code": 0, "xml": {"tests": "1", "failures": "0", "errors": "0", "skipped": "0"}}
    xml = checked(RAW / "cocotb.xml", 888, XML_HASH)
    xml_result = ET.fromstring(xml).find("testsuite").attrib
    assert {key: xml_result[key] for key in excerpt["result"]["xml"]} == excerpt["result"]["xml"]
    assert checked(RAW / "dump.fst", 4185, FST_HASH) == FST.read_bytes()
    assert checked(RAW / "live.jsonl", 5071, LIVE_HASH) == LIVE.read_bytes()
    assert checked(RAW / "picorv32.json", 405, "5d1ebde8a445dccafb619c42a8c10780b9bbcf96d79c13728da13091216d50d1")
    assert checked(RAW / "Makefile", 1488, "3739b4012744583d898218e7220e74fc9369dedd6d80173bf15a99bce76d6a2b")
    assert checked(RAW / "run_test_source.py", 18143, "567d0e6ff0d4cf41d26dc0e05fefe5aaa2e6798aa20a895ae1be61561ea0602f")
    expected = {"published_config": ("/home/gabcro/Code/Processor_CI/RV-Bench/config/cores/picorv32.json", "5d1ebde8a445dccafb619c42a8c10780b9bbcf96d79c13728da13091216d50d1"),
                "core_top": (str(CORE), SOURCE),
                "wrapper": ("/home/gabcro/Code/Processor_CI/wrappers/picorv32.sv", "a65ce8b18ab0bfc84589ae9e6f52f7678566c2d45f6c423ca89ef5dc3f8d8bae"),
                "verilator": ("/usr/bin/verilator", "d74a5f9cbe9665135fcdcfe2415894e26951d98eb5f01621c38955e6845003d9")}
    assert excerpt["pins"] == {key: {"path": path, "sha256": digest} for key, (path, digest) in expected.items()}
    for path, digest in expected.values():
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest
    assert excerpt["source_head"] == "87c89acc18994c8cf9a2311e871818e87d304568"
    assert excerpt["tool_versions"] == {"verilator": "5.054", "cocotb": "2.1.0"}
    assert excerpt["case_sha256"] == "567d0e6ff0d4cf41d26dc0e05fefe5aaa2e6798aa20a895ae1be61561ea0602f"
    assert excerpt["artifacts"]["dump.fst"] == {"size": 4185, "sha256": FST_HASH}
    assert excerpt["artifacts"]["live.jsonl"] == {"size": 5071, "sha256": LIVE_HASH}
    assert excerpt["artifacts"]["cocotb.xml"] == {"size": 888, "sha256": XML_HASH}
    assert excerpt["make_argv"] == ["make", "-j1", "-f", str(RAW / "Makefile"), "regression", "SIM_ARGS=--trace", "COCOTB_HDL_TIMEUNIT=1ns", "COCOTB_HDL_TIMEPRECISION=1ps", f"COCOTB_RESULTS_FILE={RAW / 'cocotb.xml'}"]
    cc, = [argv for argv in excerpt["frontend_argv"] if "-cc" in argv]
    assert [arg for arg in cc if arg.startswith("/") and arg.endswith((".v", ".sv"))] == [str(CORE), "/home/gabcro/Code/Processor_CI/wrappers/internal/ahblite_to_wishbone.sv", "/home/gabcro/Code/Processor_CI/wrappers/internal/axi4lite_to_wishbone.sv", "/home/gabcro/Code/Processor_CI/wrappers/internal/axi4_to_wishbone.sv", expected["wrapper"][0]]
    assert cc[cc.index("--top-module") + 1] == "processorci_top"
    assert [flag for flag in cc if flag.startswith("-D")] == ["-DSIMULATION"]
    assert all(cc.count(flag) == 1 for flag in ("--vpi", "--public-flat-rw", "--trace", "--trace-structs", "--trace-underscore", "--trace-fst"))
    assert [(r["time_ps"], r["rst_n"], r["sys_clk"]) for r in excerpt["reset_edges"]] == [(5000, 0, 1), (15000, 0, 1)]
    assert excerpt["reset_release"] == [{"kind": "reset_release", "time_ps": 20000, "rst_n": 1}]
    fetches = excerpt["accepted_fetches"]
    assert [(f["address"], f["request_time_ps"], f["response_time_ps"], f["sample_time_ps"], f["edge_time_ps"]) for f in fetches] == [(0, 33002, 33003, 34002, 34003), (4, 51005, 51006, 52005, 52006)]
    assert all(f["valid"] == f["ack"] == f["mem_instr"] == 1 and f["write"] == f["select"] == 0 and f["cycle"] < 100 and f["edge_time_ps"] < 10**6 for f in fetches)
    assert [r for r in rows if r["kind"] == "live"] == excerpt["live"]
    assert len(excerpt["live"]) == 2
    selected_events(vcd)
    for row, (time, bits) in zip(excerpt["live"], BITS.items()):
        candidate, selection, req = row["candidate"], row["selection"], row["request"]
        assert (row["time_ps"], row["address"], row["range"], row["instance_count"], row["instance_path"]) == (time, int(bits, 2), "[31:0]", 1, "processorci_top.Processor")
        assert req == {"logical_path": "Processor.mem_addr", "source_digest": SOURCE, "time_ps": time, "phase": "ReadOnly", "index": None, "width": 32}
        assert (candidate["source"], candidate["source_digest"], candidate["observed_path"], candidate["index"], candidate["width"], candidate["phase"], candidate["phase_verified"], candidate["bits"]) == ("live", SOURCE, PATH, None, 32, "ReadOnly", True, bits)
        assert (selection["selected_source"], selection["known_mask"], selection["bits"], selection["phase"], selection["observed_path"]) == ("live", "1" * 32, bits, "ReadOnly", PATH)
        wave = reader.parse_vcd(vcd, request(time), binding())
        assert wave.reason is None and wave.candidate is not None
        assert (wave.candidate.bits, wave.candidate.element_ids, wave.candidate.time_ticks, wave.candidate.phase) == (bits, ("D",), time, "settled-at-timestamp")


def test_public_observe_and_phase_boundary():
    excerpt, _, _ = evidence()
    capture = FstCapture(CORE, FST, SOURCE, FST_HASH, VCD_HASH)
    settled = observe(request(34002), binding(), capture_format="fst", capture=capture)
    assert settled.reader_reason is None
    assert (settled.selection.selected_source, settled.selection.bits, settled.selection.known_mask) == ("waveform", BITS[34002], "1" * 32)
    # Reuse the single public conversion; the second checkpoint is parsed in memory.
    wave = reader.parse_vcd(VCD.read_bytes(), request(52005, "ReadOnly"), binding()).candidate
    assert wave is not None and wave.bits == BITS[52005]
    from src.observation_contract import select_observation
    readonly = request(52005, "ReadOnly")
    mismatch = select_observation(readonly, binding(), (wave,))
    assert mismatch.selected_source == "unresolved" and mismatch.rejected[0].reason == "phase_mismatch"
    live = Candidate(**excerpt["live"][-1]["candidate"])
    selected = select_observation(readonly, binding(), (wave, live))
    assert (selected.selected_source, selected.bits, selected.known_mask) == ("live", BITS[52005], "1" * 32)


def test_coupled_pins_and_stale_inputs_fail_before_conversion(tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("unexpected conversion")
    monkeypatch.setattr(subprocess, "run", forbidden)
    old_fst = FIXTURES / "m2_picorv32_clocked_reset.fst"
    old_hash = reader.PICO_FST_SHA256
    old_vcd = reader.PICO_VCD_SHA256
    for fst, fst_hash, vcd_hash, reason in ((FST, FST_HASH, old_vcd, "unsupported_conversion"), (old_fst, old_hash, VCD_HASH, "unsupported_conversion"), (old_fst, FST_HASH, VCD_HASH, "fst_hash_mismatch")):
        assert reader.read_observation(request(34002), binding(), CORE, fst, SOURCE, fst_hash, vcd_hash).reason == reason
    bad_source = tmp_path / "core.v"
    bad_source.write_bytes(b"stale")
    assert reader.read_observation(request(34002), binding(), bad_source, FST, SOURCE, FST_HASH, VCD_HASH).reason == "source_hash_mismatch"
    assert reader.read_observation(request(34002), binding(), CORE, FST, "0" * 64, FST_HASH, VCD_HASH).reason == "invalid_pin"
    assert reader.read_observation(request(34002), replace(binding(), waveform_path=PATH + "_wrong"), CORE, FST, SOURCE, FST_HASH, VCD_HASH).reason == "width_mismatch"


@pytest.mark.parametrize("old,new,reason", ((b"D mem_addr [31:0]", b"D mem_addr [30:0]", "width_mismatch"), (b"D mem_addr [31:0]", b"E mem_addr [31:0]", "identifier_mismatch"), (b"D mem_addr [31:0]", b"D other_addr [31:0]", "missing_path"), (b"$timescale\n\t1ps", b"$timescale\n\t2ps", "conflicting_timescale"), (b"b00000000000000000000000000000100 D", b"b0000000000000000000000000000010X D", "invalid_bits")))
def test_malformed_selected_trace(old, new, reason):
    raw = VCD.read_bytes()
    assert old in raw
    assert reader.parse_vcd(raw.replace(old, new, 1), request(52005), binding()).reason == reason


def test_duplicate_declaration_event_and_altered_live_bits():
    raw = VCD.read_bytes()
    declaration = b"$var wire 32 D mem_addr [31:0] $end\n"
    assert raw.count(declaration) == 1
    assert reader.parse_vcd(raw.replace(declaration, declaration * 2), request(34002), binding()).reason == "duplicate_path"
    assert reader.parse_vcd(raw.replace(declaration, declaration + b"$var wire 32 D other_addr [31:0] $end\n"), request(34002), binding()).reason == "duplicate_identifier"
    event = b"b00000000000000000000000000000000 D\n"
    assert raw.count(event) == 1
    assert reader.parse_vcd(raw.replace(event, event * 2), request(34002), binding()).reason == "ambiguous_events"
    assert reader.parse_vcd(raw, request(-1), binding()).reason == "time_mismatch"
    from src.observation_contract import select_observation
    excerpt, _, _ = evidence()
    altered = Candidate(**{**excerpt["live"][0]["candidate"], "bits": BITS[52005]})
    selection = select_observation(request(34002, "ReadOnly"), binding(), (altered,))
    assert selection.selected_source == "live" and selection.bits != BITS[34002]
