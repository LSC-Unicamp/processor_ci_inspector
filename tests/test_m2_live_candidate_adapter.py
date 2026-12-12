"""Focused fixture-only checks for the bounded live candidate adapter."""
from dataclasses import replace
import asyncio
import json
import os
from pathlib import Path
import subprocess
from unittest.mock import patch
import xml.etree.ElementTree as ET

import pytest

from src import live_observation_reader as live_reader
from src.live_observation_reader import LiveRead, read_batch
from src.observation_contract import Candidate, Request, select_observation
from src.observation_provider import FstCapture, observe
from test_m2_binding_provenance import EXCERPT, bind, literals, load_excerpt
from test_m2_cross_format_parity import (_fixture, _hash, _launcher,
                                         create_neutral_cocotb_makefile, load_inspector_inputs)

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ("internal_word", "words[0]", "words[1]", "sentinel")
ORACLE = {5000: ("00000000", "00000000", "01010101", "UUUUUUUU"),
          15000: ("10100011", "10100011", "01011100", "UUUUUUUU")}


def reviewed(time):
    run = load_excerpt(EXCERPT.read_text())["runs"]["ghdl"]
    source = literals()
    result = []
    for field in FIELDS:
        binding = bind("ghdl", run, field, source["VHDL_CORE"], source["VHDL_WRAPPER"])
        assert binding is not None
        request = Request(binding.logical_path, binding.source_digest, time, "ReadOnly", binding.index, 8)
        indices = run["live"][0]["fields"][field]["indices"]
        result.append(LiveRead(request, binding, tuple(indices) if indices is not None else None))
    return tuple(result)


class Handle:
    def __init__(self, path, *, bits="00000000", width=8, children=None, indices=None, error=False):
        self._path, self.bits, self.width = path, bits, width
        self.children, self.range, self.error = children or {}, indices, error

    def __getattr__(self, name):
        try:
            return self.children[name]
        except KeyError:
            raise AttributeError(name) from None

    def __getitem__(self, index):
        return self.children[index]

    def __len__(self):
        return self.width

    @property
    def value(self):
        if self.error:
            raise RuntimeError("read failure")
        return self.bits


def fake_dut():
    core = "processorci_top.u_core"
    word = Handle(core + ".words", indices=(0, 1), children={
        0: Handle(core + ".words[0]"), 1: Handle(core + ".words[1]")})
    return Handle("processorci_top", children={"u_core": Handle(core, children={
        "internal_word": Handle(core + ".internal_word"), "words": word,
        "sentinel": Handle(core + ".sentinel", bits="UUUUUUUU")})})


async def sample(items, dut=None, time=5000):
    count = []
    async def trigger():
        count.append(1)
    with patch.object(live_reader, "_await_readonly", trigger), patch.object(live_reader, "_time_ps", lambda: time):
        result = await read_batch(dut or fake_dut(), items)
    assert count == [1]
    return result


def test_pure_success_and_unknown_mask():
    items = reviewed(5000)
    results = asyncio.run(sample(items))
    assert all(x.reason is None and x.candidate.phase_verified for x in results)
    assert results[-1].candidate.bits == "UUUUUUUU"
    selected = select_observation(items[-1].request, items[-1].binding, (results[-1].candidate,))
    assert selected.selected_source == "live" and selected.known_mask == "00000000"
    settled = Candidate("waveform", items[-1].binding.source_digest,
                        items[-1].binding.waveform_path, 5000, "settled-at-timestamp",
                        None, 8, "UUUUUUUU", phase_verified=True,
                        element_ids=items[-1].binding.waveform_element_ids,
                        time_unit_ps_proofs=(1,), time_ticks=5000)
    rejected = select_observation(items[-1].request, items[-1].binding, (settled,))
    assert rejected.selected_source == "unresolved"
    assert rejected.rejected[0].reason == "phase_mismatch"


@pytest.mark.parametrize("change,reason", [
    ("digest", "source_mismatch"), ("unverified", "unverified_binding"),
    ("missing", "missing_handle"), ("path", "path_mismatch"),
    ("range", "array_range_mismatch"), ("index", "index_mismatch"),
    ("width", "width_mismatch"), ("bits", "invalid_bits"),
    ("read", "value_read_error"), ("length", "bit_length_mismatch"),
    ("time", "time_mismatch"),
    ("phase", "unsupported_phase")])
def test_pure_failures(change, reason):
    item = reviewed(5000)[1 if change in ("range", "index") else 0]
    dut = fake_dut()
    core = dut.children["u_core"]
    if change == "digest": item = replace(item, request=replace(item.request, source_digest="a" * 64))
    if change == "unverified": item = replace(item, binding=replace(item.binding, source_verified=False))
    if change == "missing": del core.children["internal_word"]
    if change == "path": core.children["internal_word"]._path += "_wrong"
    if change == "range": core.children["words"].range = (1, 0)
    if change == "index": item = replace(item, request=replace(item.request, index=1))
    if change == "width": core.children["internal_word"].width = 7
    if change == "bits": core.children["internal_word"].bits = "0000000Q"
    if change == "read": core.children["internal_word"].error = True
    if change == "length": core.children["internal_word"].bits = "0000000"
    if change == "time": item = replace(item, request=replace(item.request, time_ps=4999))
    if change == "phase": item = replace(item, request=replace(item.request, phase="settled-at-timestamp"))
    result, = asyncio.run(sample((item,), dut))
    assert result.reason == reason and result.candidate is None


def test_missing_range_and_phase_proof():
    item = reviewed(5000)[1]
    missing_range, = asyncio.run(sample((replace(item, array_range=None),)))
    assert missing_range.reason == "index_mismatch" and missing_range.candidate is None
    async def broken():
        raise RuntimeError("trigger failed")
    with patch.object(live_reader, "_await_readonly", broken), patch.object(live_reader, "_time_ps", lambda: 5000):
        results = asyncio.run(read_batch(fake_dut(), reviewed(5000)))
    assert len(results) == 4
    assert all(x.reason == "phase_unverified" and x.candidate is None for x in results)


def test_adapter_does_not_erase_reader_or_selection_reasons(tmp_path):
    item = reviewed(5000)[0]
    result, = asyncio.run(sample((item,)))
    assert result.candidate is not None
    source = tmp_path / "parity_core.sv"
    source.write_bytes(literals()["SV_CORE"])
    # The reader's independent conversion failure remains visible when live wins.
    from test_m2_binding_provenance import PINS, bind, load_excerpt
    run = load_excerpt(EXCERPT.read_text())["runs"]["verilator"]
    sources = literals()
    binding = bind("verilator", run, "internal_word", sources["SV_CORE"], sources["SV_WRAPPER"])
    assert binding is not None
    request = Request(binding.logical_path, binding.source_digest, 5000, "ReadOnly", None, 8)
    capture = FstCapture(source, ROOT / "tests/fixtures/m2_parity_verilator.fst",
                         binding.source_digest, PINS["verilator"][4], "0" * 64)
    live = replace(result.candidate, source_digest=binding.source_digest,
                   observed_path=binding.live_path)
    provided = observe(request, binding, capture_format="fst", capture=capture, live_candidate=live)
    assert provided.reader_reason == "unsupported_conversion"
    assert provided.selection.selected_source == "live"
    rejected = observe(request, binding, capture_format="fst", capture=capture,
                       live_candidate=replace(live, observed_path="wrong"))
    assert rejected.reader_reason == "unsupported_conversion"
    assert rejected.selection.selected_source == "unresolved"
    assert [(x.source, x.reason) for x in rejected.selection.rejected] == [("live", "path_mismatch")]


@pytest.mark.skipif(os.environ.get("M2_LIVE_ADAPTER") != "1", reason="single opt-in GHDL run")
def test_pinned_ghdl_live_adapter(tmp_path):
    envdir = Path("/tmp/hdl4b-cocotb-2.1")
    python, config = envdir / "bin/python", envdir / "bin/cocotb-config"
    assert python.is_file() and config.is_file()
    versions = {"ghdl": subprocess.check_output(["/usr/bin/ghdl", "--version"], text=True).splitlines()[0],
                "cocotb_config": subprocess.check_output([str(config), "--version"], text=True).strip(),
                "cocotb_python": subprocess.check_output([str(python), "-c", "import cocotb; print(cocotb.__version__)"], text=True).strip()}
    assert versions["ghdl"].startswith("GHDL 6.0.0")
    assert versions["cocotb_config"] == versions["cocotb_python"] == "2.1.0"
    root = tmp_path / "ghdl"
    wrappers, hashes = _fixture(root, "ghdl")
    assert hashes["source"] == "34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0"
    assert hashes["wrapper"] == "f6e9da8e0522937d504606e5273360d8b85b9ba11d5c7e6fee5608533fb15284"
    assert hashes["config"] == "8f5ac0230bcca793d2b7994a1f2220bc762e1006178cb930ded0c6864d2e154a"
    payload = []
    for time in (5000, 15000):
        payload.append([{"request": vars(x.request), "binding": vars(x.binding),
                         "array_range": x.array_range} for x in reviewed(time)])
    (root / "bindings.json").write_text(json.dumps(payload))
    (root / "m2_parity.py").write_text(COCOTB_TEST)
    hashes["cocotb"] = _hash(root / "m2_parity.py")
    scratch = root / "scratch"
    scratch.mkdir()
    argv_log = scratch / "argv.jsonl"
    inputs = load_inspector_inputs(root / "parity.json", source_root=root,
                                   source_revision="abc123", frontend="ghdl",
                                   frontend_version="6.0.0", defaults={"timeout_seconds": 30})
    makefile = create_neutral_cocotb_makefile(
        inputs, str(wrappers), str(root / "out"), str(root), False,
        frontend_path=_launcher("/usr/bin/ghdl", argv_log, scratch),
        cocotb_name="m2_parity", makefile_path=scratch / "Makefile")
    command = ["make", "-f", str(makefile), "regression", "SIM_ARGS=--wave=trace.ghw",
               "COCOTB_HDL_TIMEUNIT=1ns", "COCOTB_HDL_TIMEPRECISION=1ps",
               f"COCOTB_RESULTS_FILE={scratch / 'cocotb.xml'}"]
    proc = subprocess.run(command, cwd=scratch, capture_output=True, text=True, timeout=90,
                          env={**os.environ, "PATH": str(envdir / "bin") + os.pathsep + os.environ["PATH"],
                               "PYTHONPATH": str(ROOT) + os.pathsep + str(root)})
    log = proc.stdout + proc.stderr
    (scratch / "run.log").write_text(log)
    argv = [json.loads(line) for line in argv_log.read_text().splitlines()]
    rows = [json.loads(line.split("M2_ADAPTER_JSON=", 1)[1]) for line in log.splitlines()
            if "M2_ADAPTER_JSON=" in line]
    xml = ET.parse(scratch / "cocotb.xml") if (scratch / "cocotb.xml").is_file() else None
    report = {"versions": versions, "command": command, "ghdl_argv": argv,
              "hashes": hashes, "makefile_sha256": _hash(makefile),
              "trace": {"bytes": (scratch / "trace.ghw").stat().st_size,
                        "sha256": _hash(scratch / "trace.ghw")} if (scratch / "trace.ghw").is_file() else None,
              "returncode": proc.returncode, "xml": {"tests": len(list(xml.iter("testcase"))),
              "failures": len(list(xml.iter("failure"))), "errors": len(list(xml.iter("error")))} if xml else None,
              "candidates": rows, "run_log": str(scratch / "run.log")}
    report_path = tmp_path / "checkpoint.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    print("M2_ADAPTER_REPORT=" + str(report_path))
    assert proc.returncode == 0 and report["xml"] == {"tests": 1, "failures": 0, "errors": 0}, log[-6000:]
    assert len(rows) == 2 and [x["time_ps"] for x in rows] == [5000, 15000]
    assert report["trace"]["sha256"] == "de5e1f1ab1fb901080288b4822ccc0eac97b43312861045d95dc531e19319427"
    for row in rows:
        assert tuple(row["bits"]) == ORACLE[row["time_ps"]]
        assert row["paths"] == [x.binding.live_path for x in reviewed(row["time_ps"])]
        assert row["widths"] == [8] * 4 and row["ranges"] == [None, [0, 1], [0, 1], None]
        assert row["sentinel_mask"] == "00000000" and row["settled_only"] == "phase_mismatch"


COCOTB_TEST = '''\
import json
from pathlib import Path
import cocotb
from cocotb.triggers import Timer
from src.live_observation_reader import LiveRead, read_batch
from src.observation_contract import Binding, Candidate, Request, select_observation

PAYLOAD = json.loads(Path(__file__).with_name('bindings.json').read_text())

async def checkpoint(dut, offset):
    items = tuple(LiveRead(Request(**row['request']),
                           Binding(**{**row['binding'], 'waveform_element_ids': tuple(row['binding']['waveform_element_ids'])}),
                           tuple(row['array_range']) if row['array_range'] is not None else None)
                  for row in PAYLOAD[offset])
    results = await read_batch(dut, items)
    assert all(x.reason is None and x.candidate is not None for x in results), results
    candidates = [x.candidate for x in results]
    for item, candidate in zip(items, candidates):
        selected = select_observation(item.request, item.binding, (candidate,))
        assert selected.selected_source == 'live'
    sentinel = select_observation(items[-1].request, items[-1].binding, (candidates[-1],))
    binding = items[-1].binding
    settled = Candidate('waveform', binding.source_digest, binding.waveform_path,
                        items[-1].request.time_ps, 'settled-at-timestamp', None, 8,
                        candidates[-1].bits, phase_verified=True,
                        element_ids=binding.waveform_element_ids,
                        time_unit_ps_proofs=(1,), time_ticks=items[-1].request.time_ps)
    settled_only = select_observation(items[-1].request, binding, (settled,))
    assert settled_only.selected_source == 'unresolved'
    array = dut.u_core.words
    record = {'time_ps': candidates[0].time_ps, 'phase': candidates[0].phase,
              'bits': [x.bits for x in candidates], 'paths': [x.observed_path for x in candidates],
              'widths': [x.width for x in candidates], 'ranges': [None, list(array.range), list(array.range), None],
              'sentinel_mask': sentinel.known_mask, 'settled_only': settled_only.rejected[0].reason}
    dut._log.info('M2_ADAPTER_JSON=' + json.dumps(record, sort_keys=True))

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
