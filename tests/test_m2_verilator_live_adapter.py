"""One opt-in Verilator check of the reviewed fixture's ReadOnly adapter."""
import json
import os
import hashlib
from pathlib import Path
import subprocess
import time
import xml.etree.ElementTree as ET

import pytest

from src.fst_observation_reader import read_observation
from src.observation_contract import Candidate, Request, select_observation
from test_m2_binding_provenance import EXCERPT, bind, literals, load_excerpt
from test_m2_cross_format_parity import (_fixture, _hash, _launcher,
                                         create_neutral_cocotb_makefile, load_inspector_inputs)
from test_m2_fst_date_drift import CANONICAL_HASH, convert, without_header_date

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ("internal_word", "words[0]", "words[1]")
ORACLE = {5000: ("00000000", "00000000", "01010101"),
          15000: ("10100011", "10100011", "01011100")}

COCOTB_TEST = '''\
import json
from pathlib import Path
import cocotb
from cocotb.triggers import Timer
from src.live_observation_reader import LiveRead, read_batch
from src.observation_contract import Binding, Request, select_observation

PAYLOAD = json.loads(Path(__file__).with_name('bindings.json').read_text())
ORACLE = {5000: ('00000000', '00000000', '01010101'),
          15000: ('10100011', '10100011', '01011100')}

async def checkpoint(dut, offset):
    items = tuple(LiveRead(Request(**row['request']),
                           Binding(**{**row['binding'],
                                      'waveform_element_ids': tuple(row['binding']['waveform_element_ids'])}),
                           tuple(row['array_range']) if row['array_range'] is not None else None)
                  for row in PAYLOAD[offset])
    results = await read_batch(dut, items)
    assert all(x.reason is None and x.candidate is not None for x in results), results
    candidates = [x.candidate for x in results]
    tick = items[0].request.time_ps
    assert all(x.time_ps == tick and x.phase == 'ReadOnly' and x.phase_verified for x in candidates)
    assert tuple(x.bits for x in candidates) == ORACLE[tick]
    ports = {name: str(getattr(dut, name).value).upper()
             for name in ('sys_clk', 'sys_rst', 'data_in', 'data_out')}
    expected = ({'sys_clk': '1', 'sys_rst': '1', 'data_in': '00000000', 'data_out': '00000000'}
                if tick == 5000 else
                {'sys_clk': '1', 'sys_rst': '0', 'data_in': '10100011', 'data_out': '10100011'})
    assert ports == expected
    selections = [select_observation(item.request, item.binding, (candidate,))
                  for item, candidate in zip(items, candidates)]
    assert all(x.selected_source == 'live' and x.known_mask == '11111111' for x in selections)
    record = {'time_ps': tick, 'phase': 'ReadOnly', 'ports': ports,
              'candidates': [vars(x) for x in candidates],
              'ranges': [None, list(dut.u_core.words.range), list(dut.u_core.words.range)],
              'selected': [x.selected_source for x in selections],
              'known_masks': [x.known_mask for x in selections]}
    dut._log.info('M2_VERILATOR_ADAPTER_JSON=' + json.dumps(record, sort_keys=True))

@cocotb.test()
async def live_adapter(dut):
    dut.sys_clk.value = 0
    dut.sys_rst.value = 1
    dut.data_in.value = 0
    await Timer(5, unit='ns')
    dut.sys_clk.value = 1
    await checkpoint(dut, 0)
    await Timer(5, unit='ns')
    dut.sys_clk.value = 0
    dut.sys_rst.value = 0
    dut.data_in.value = 0xA3
    await Timer(5, unit='ns')
    dut.sys_clk.value = 1
    await checkpoint(dut, 1)
'''


def reviewed(time):
    run = load_excerpt(EXCERPT.read_text())["runs"]["verilator"]
    source = literals()
    items = []
    for field in FIELDS:
        binding = bind("verilator", run, field, source["SV_CORE"], source["SV_WRAPPER"])
        assert binding is not None and binding.source_verified
        request = Request(binding.logical_path, binding.source_digest, time, "ReadOnly", binding.index, 8)
        indices = run["live"][0]["fields"][field]["indices"]
        items.append({"request": vars(request), "binding": vars(binding), "array_range": indices})
    return items


@pytest.mark.skipif(os.environ.get("M2_VERILATOR_ADAPTER") != "1", reason="bounded opt-in Verilator run")
def test_pinned_verilator_live_adapter(tmp_path):
    envdir = Path("/tmp/hdl4b-cocotb-2.1")
    python, config = envdir / "bin/python", envdir / "bin/cocotb-config"
    assert all(p.is_file() for p in (python, config, Path("/usr/bin/verilator"), Path("/usr/bin/fst2vcd")))
    versions = {"verilator": subprocess.check_output(["/usr/bin/verilator", "--version"], text=True).strip(),
                "cocotb_config": subprocess.check_output([str(config), "--version"], text=True).strip(),
                "cocotb_python": subprocess.check_output([str(python), "-c", "import cocotb; print(cocotb.__version__)"], text=True).strip()}
    assert versions["verilator"].startswith("Verilator 5.054"), versions
    assert versions["cocotb_config"] == versions["cocotb_python"] == "2.1.0", versions
    root = tmp_path / "verilator"
    wrappers, hashes = _fixture(root, "verilator")
    assert hashes["source"] == "c5ae5537ca8eebc339b1058ccc6719a87efe3c02a5c64b3d386e3b2fbd510baf"
    assert hashes["wrapper"] == "942c262e5d7090213f904edc7d6336669886969f3c1b62fb8cd7490a76cdc827"
    assert hashes["config"] == "01ca1e33fe490e178f4abb113d472509060f35df8f6185ac89894314c04bdff3"
    payload = [reviewed(time) for time in (5000, 15000)]
    (root / "bindings.json").write_text(json.dumps(payload, sort_keys=True) + "\n")
    (root / "m2_parity.py").write_text(COCOTB_TEST)
    hashes["cocotb"] = _hash(root / "m2_parity.py")
    hashes["bindings"] = _hash(root / "bindings.json")
    scratch = root / "scratch"
    scratch.mkdir()
    argv_log = scratch / "argv.jsonl"
    inputs = load_inspector_inputs(root / "parity.json", source_root=root,
                                   source_revision="abc123", frontend="verilator",
                                   frontend_version="5.054", defaults={"timeout_seconds": 30})
    makefile = create_neutral_cocotb_makefile(
        inputs, str(wrappers), str(root / "out"), str(root), False,
        frontend_path=_launcher("/usr/bin/verilator", argv_log, scratch),
        cocotb_name="m2_parity", makefile_path=scratch / "Makefile")
    make_hash = _hash(makefile)
    command = ["make", "-f", str(makefile), "regression", "SIM_ARGS=--trace",
               "COCOTB_HDL_TIMEUNIT=1ns", "COCOTB_HDL_TIMEPRECISION=1ps",
               f"COCOTB_RESULTS_FILE={scratch / 'cocotb.xml'}"]
    start = time.monotonic()
    proc = subprocess.run(command, cwd=scratch, capture_output=True, text=True, timeout=90,
                          env={**os.environ, "PATH": str(envdir / "bin") + os.pathsep + os.environ["PATH"],
                               "PYTHONPATH": str(ROOT) + os.pathsep + str(root)})
    log = proc.stdout + proc.stderr
    (scratch / "run.log").write_text(log)
    argv = [json.loads(line) for line in argv_log.read_text().splitlines()] if argv_log.exists() else []
    compiles = [line for line in argv if "-cc" in line]
    rows = [json.loads(line.split("M2_VERILATOR_ADAPTER_JSON=", 1)[1]) for line in log.splitlines()
            if "M2_VERILATOR_ADAPTER_JSON=" in line]
    xml_path = scratch / "cocotb.xml"
    xml = None
    if xml_path.is_file():
        tree = ET.parse(xml_path)
        xml = {"tests": len(list(tree.iter("testcase"))), "failures": len(list(tree.iter("failure"))),
               "errors": len(list(tree.iter("error"))), "text": xml_path.read_text()}
    trace = scratch / "dump.fst"
    trace_info = {"bytes": trace.stat().st_size, "sha256": _hash(trace)} if trace.is_file() else None
    report = {"versions": versions, "command": command, "frontend_argv": argv,
              "returncode": proc.returncode, "duration_seconds": time.monotonic() - start,
              "hashes": hashes, "makefile_sha256": make_hash, "xml": xml,
              "trace": trace_info, "candidates": rows, "reader": []}
    report_path = tmp_path / "checkpoint.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    print("M2_VERILATOR_ADAPTER_REPORT=" + str(report_path))
    assert _hash(makefile) == make_hash
    assert len(compiles) == 1 and compiles[0].count("--trace-fst") == 1, report_path
    assert all(flag in compiles[0] for flag in ("--vpi", "--public-flat-rw", "--trace-structs", "--trace-underscore")), report_path
    assert proc.returncode == 0 and "Initialized cocotb v2.1.0" in log, report_path
    assert xml and (xml["tests"], xml["failures"], xml["errors"]) == (1, 0, 0), report_path
    assert trace_info is not None and trace_info["bytes"] == 679, report_path
    # Raw FST and VCD hashes are retained for this run. Verilator's FST $date
    # may change, so require exact identity of every byte outside that block.
    converted = convert(trace)
    converted_hash = hashlib.sha256(converted).hexdigest()
    normalized_hash = hashlib.sha256(without_header_date(converted)).hexdigest()
    report["trace_conversion"] = {"bytes": len(converted), "sha256": converted_hash,
                                  "date_removed_sha256": normalized_hash}
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    assert len(converted) == 1077 and normalized_hash == CANONICAL_HASH, report_path
    assert [row["time_ps"] for row in rows] == [5000, 15000], report_path
    for offset, row in enumerate(rows):
        tick = row["time_ps"]
        assert row["phase"] == "ReadOnly" and row["ranges"] == [None, [0, 1], [0, 1]], report_path
        assert row["selected"] == ["live"] * 3 and row["known_masks"] == ["11111111"] * 3, report_path
        for item, raw, bits in zip(payload[offset], row["candidates"], ORACLE[tick]):
            request = Request(**item["request"])
            binding = item["binding"]
            assert (raw["source"], raw["source_digest"], raw["observed_path"], raw["time_ps"],
                    raw["phase"], raw["index"], raw["width"], raw["bits"], raw["phase_verified"]) == (
                    "live", binding["source_digest"], binding["live_path"], tick, "ReadOnly",
                    binding["index"], 8, bits, True), report_path
            from src.observation_contract import Binding
            bound = Binding(**{**binding, "waveform_element_ids": tuple(binding["waveform_element_ids"])})
            live = Candidate(**{**raw, "element_ids": tuple(raw["element_ids"]),
                                "time_unit_ps_proofs": tuple(raw["time_unit_ps_proofs"])})
            chosen = select_observation(request, bound, (live,))
            assert chosen.selected_source == "live" and chosen.known_mask == "11111111", report_path
            settled = read_observation(request, bound, root / "parity_core.sv", trace,
                                       binding["source_digest"], trace_info["sha256"], converted_hash)
            report["reader"].append({"time_ps": tick, "field": bound.logical_path,
                                     "reason": settled.reason, "candidate": vars(settled.candidate) if settled.candidate else None})
            assert settled.reason is None and settled.candidate is not None, report_path
            assert settled.candidate.bits == bits and settled.candidate.element_ids == bound.waveform_element_ids, report_path
            rejected = select_observation(request, bound, (settled.candidate,))
            assert rejected.selected_source == "unresolved" and [(x.source, x.reason) for x in rejected.rejected] == [("waveform", "phase_mismatch")], report_path
    report_path.write_text(json.dumps(report, indent=2) + "\n")
