"""One opt-in native NVC checkpoint for the public live batch reader."""

from dataclasses import asdict, replace
import asyncio
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
from unittest.mock import patch
import xml.etree.ElementTree as ET

import pytest

from src import live_observation_reader as reader
from src.live_observation_reader import LiveRead, read_batch
from src.observation_contract import Binding, Request
from test_m2_cross_format_parity import _fixture, _hash, _launcher, VHDL_CORE, VHDL_WRAPPER, create_neutral_cocotb_makefile, load_inspector_inputs
from test_m2_nvc_binding_provenance import (EXCERPT, TRACE, CONVERTER, SOURCE_PIN, WRAPPER_PIN, CONFIG_PIN,
    EXCERPT_PIN, TRACE_PIN, CONVERTER_PIN, VCD_PIN, bind, digest, load_excerpt, parse_declarations, trace_ok)

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ("internal_word", "words[0]", "words[1]", "sentinel")
ORACLE = {5000: ("00000000", "00000000", "01010101", "UUUUUUUU"),
          15000: ("10100011", "10100011", "01011100", "UUUUUUUU")}
NVC_PIN = "d3aa823ab66419f6a962c51a4a06f9e061f4800db104ff479ccd6d38e2567ea0"

CASE = '''\
import json
from dataclasses import asdict
import cocotb
from cocotb.triggers import Timer
from src.live_observation_reader import LiveRead, read_batch
from src.observation_contract import Binding, Request, Candidate, select_observation

BINDINGS = [Binding(**entry) for entry in json.loads(__BINDINGS__)]
FIELDS = ('internal_word', 'words[0]', 'words[1]', 'sentinel')
ORACLE = {5000: ('00000000', '00000000', '01010101', 'UUUUUUUU'),
          15000: ('10100011', '10100011', '01011100', 'UUUUUUUU')}

async def checkpoint(dut, tick, rst, data):
    items = tuple(LiveRead(Request(b.logical_path, b.source_digest, tick, 'ReadOnly', b.index, 8),
                           b, (0, 1) if b.index is not None else None) for b in BINDINGS)
    results = await read_batch(dut, items)
    row = {'time_ps': tick, 'fields': {name: {'reason': result.reason,
           'candidate': asdict(result.candidate) if result.candidate else None}
           for name, result in zip(FIELDS, results)}}
    dut._log.info('M2_NVC_BATCH_JSON=' + json.dumps(row, sort_keys=True))
    assert len(results) == 4
    for name, bits, item, result in zip(FIELDS, ORACLE[tick], items, results):
        candidate = result.candidate
        assert result.reason is None and candidate is not None, (name, result)
        assert (candidate.source, candidate.source_digest, candidate.observed_path, candidate.time_ps,
                candidate.phase, candidate.phase_verified, candidate.index, candidate.width, candidate.bits) == (
                'live', item.binding.source_digest, item.binding.live_path, tick, 'ReadOnly', True,
                item.binding.index, 8, bits), (name, candidate)
        selected = select_observation(item.request, item.binding, (candidate,))
        assert selected.selected_source == 'live' and selected.bits == bits
        assert selected.known_mask == ('00000000' if name == 'sentinel' else '11111111')
        settled = Candidate('waveform', item.binding.source_digest, item.binding.waveform_path,
                            tick, 'settled-at-timestamp', item.binding.index, 8, bits,
                            phase_verified=True, element_ids=item.binding.waveform_element_ids,
                            time_unit_ps_proofs=(1,), time_ticks=tick)
        rejected = select_observation(item.request, item.binding, (settled,))
        assert rejected.selected_source == 'unresolved' and rejected.rejected[0].reason == 'phase_mismatch'
    assert list(dut.u_core.words.range) == [0, 1]
    ports = {name: str(getattr(dut, name).value).upper() for name in
             ('sys_clk', 'sys_rst', 'data_in', 'data_out')}
    assert ports == {'sys_clk': '1', 'sys_rst': str(rst),
                     'data_in': f'{data:08b}', 'data_out': f'{data:08b}'}
    dut._log.info('M2_NVC_PORTS_JSON=' + json.dumps({'time_ps': tick, 'ports': ports}, sort_keys=True))

@cocotb.test()
async def observe(dut):
    dut.sys_clk.value = 0; dut.sys_rst.value = 1; dut.data_in.value = 0
    await Timer(5, unit='ns'); dut.sys_clk.value = 1
    await checkpoint(dut, 5000, 1, 0)
    await Timer(5, unit='ns')
    dut.sys_clk.value = 0; dut.sys_rst.value = 0; dut.data_in.value = 0xA3
    await Timer(5, unit='ns'); dut.sys_clk.value = 1
    await checkpoint(dut, 15000, 0, 0xA3)
'''


def _bindings():
    core, wrapper = VHDL_CORE.encode(), VHDL_WRAPPER.encode()
    assert (digest(core), digest(wrapper)) == (SOURCE_PIN, WRAPPER_PIN), "source pin changed"
    raw = EXCERPT.read_bytes()
    assert (len(raw), digest(raw)) == (2502, EXCERPT_PIN), "excerpt pin changed"
    fst = TRACE.read_bytes()
    assert (len(fst), digest(fst)) == (498, TRACE_PIN), "provenance FST pin changed"
    assert _hash(CONVERTER) == CONVERTER_PIN, "converter pin changed"
    # One bounded conversion of the committed trace, solely for declaration provenance.
    import resource
    with __import__('tempfile').TemporaryFile() as out:
        def cap():
            resource.setrlimit(resource.RLIMIT_FSIZE, (16 * 1024, 16 * 1024))
        proc = subprocess.run((str(CONVERTER), str(TRACE)), stdout=out, stderr=subprocess.PIPE,
                              timeout=5, preexec_fn=cap)
        assert proc.returncode == 0 and out.tell() <= 16 * 1024
        out.seek(0)
        vcd = out.read(16 * 1024 + 1)
    assert (len(vcd), digest(vcd)) == (877, VCD_PIN), "provenance VCD pin changed"
    declarations = parse_declarations(vcd)
    assert trace_ok(declarations)
    run = load_excerpt(raw)
    bindings = [bind(field, tick, core, wrapper, run, declarations)
                for tick in (5000, 15000) for field in FIELDS]
    assert all(b is not None and b.source_verified for b in bindings)
    assert bindings[:4] == bindings[4:]
    return bindings[:4]


class Handle:
    def __init__(self, path, bits="00000000", width=8, children=None, indices=None):
        self._path, self.value, self.width = path, bits, width
        self.children, self.range = children or {}, indices

    def __getattr__(self, name):
        try:
            return self.children[name]
        except KeyError:
            raise AttributeError(name) from None

    def __getitem__(self, index):
        return self.children[index]

    def __len__(self):
        return self.width


def pure_item():
    path = "processorci_top.u_core.words[0]"
    binding = Binding("u_core.words[0]", SOURCE_PIN, 0, 8, path, path + "[7:0]", ("'",), True)
    request = Request(binding.logical_path, SOURCE_PIN, 5000, "ReadOnly", 0, 8)
    word = Handle(path)
    array = Handle("processorci_top.u_core.words", children={0: word}, indices=(0, 1))
    core = Handle("processorci_top.u_core", children={"words": array})
    return LiveRead(request, binding, (0, 1)), Handle("processorci_top", children={"u_core": core})


@pytest.mark.parametrize("change,reason", [
    ("trigger", "phase_unverified"), ("absent_trigger", "phase_unverified"),
    ("time", "time_mismatch"), ("digest", "source_mismatch"),
    ("path", "path_mismatch"), ("index", "index_mismatch"),
    ("range", "array_range_mismatch"), ("width", "width_mismatch"),
    ("missing", "missing_handle")])
def test_pure_fail_closed_controls(change, reason):
    item, dut = pure_item()
    array = dut.children["u_core"].children["words"]
    if change == "time":
        item = replace(item, request=replace(item.request, time_ps=4999))
    elif change == "digest":
        item = replace(item, request=replace(item.request, source_digest="a" * 64))
    elif change == "path":
        array.children[0]._path += "_wrong"
    elif change == "index":
        item = replace(item, request=replace(item.request, index=1))
    elif change == "range":
        array.range = (1, 0)
    elif change == "width":
        array.children[0].width = 7
    elif change == "missing":
        del array.children[0]
    async def trigger():
        if change == "trigger":
            raise RuntimeError("failed")
        if change == "absent_trigger":
            raise ImportError("ReadOnly unavailable")
    with patch.object(reader, "_await_readonly", trigger), patch.object(reader, "_time_ps", lambda: 5000):
        result, = asyncio.run(read_batch(dut, (item,)))
    assert result.reason == reason and result.candidate is None


@pytest.mark.skipif(os.environ.get("M2_NVC_READ_BATCH") != "1", reason="one opt-in native NVC run")
def test_native_nvc_public_read_batch(tmp_path):
    envdir = Path("/tmp/hdl4b-cocotb-2.1")
    versions = {"nvc": subprocess.check_output(["/usr/bin/nvc", "--version"], text=True).splitlines()[0],
                "cocotb_config": subprocess.check_output([str(envdir / "bin/cocotb-config"), "--version"], text=True).strip(),
                "cocotb_python": subprocess.check_output([str(envdir / "bin/python"), "-c", "import cocotb; print(cocotb.__version__)"], text=True).strip()}
    assert versions == {"nvc": "nvc 1.23.1 (Using LLVM 23.1.5)", "cocotb_config": "2.1.0", "cocotb_python": "2.1.0"}, "dependency changed: version"
    assert _hash("/usr/bin/nvc") == NVC_PIN, "dependency changed: NVC bytes"
    bindings = _bindings()
    root = tmp_path / "fixture"
    wrappers, hashes = _fixture(root, "nvc")
    assert all(hashes[k] == v for k, v in (("source", SOURCE_PIN), ("wrapper", WRAPPER_PIN), ("config", CONFIG_PIN))), "fixture changed"
    case = root / "m2_parity.py"
    case.write_text(CASE.replace("__BINDINGS__", repr(json.dumps([asdict(b) for b in bindings]))))
    hashes["case"] = _hash(case)
    hashes.pop("cocotb")
    scratch = root / "scratch"; scratch.mkdir()
    argv_log = scratch / "argv.jsonl"
    inputs = load_inspector_inputs(root / "parity.json", source_root=root, source_revision="abc123",
                                   frontend="nvc", frontend_version="1.23.1", defaults={"timeout_seconds": 30})
    makefile = create_neutral_cocotb_makefile(inputs, str(wrappers), str(root / "out"), str(root), False,
        frontend_path=_launcher("/usr/bin/nvc", argv_log, scratch), cocotb_name="m2_parity", makefile_path=scratch / "Makefile")
    command = ["make", "-j1", "-f", str(makefile), "regression",
               "SIM_ARGS=--format=fst --wave=trace.fst --dump-arrays=2",
               "COCOTB_HDL_TIMEUNIT=1ns", "COCOTB_HDL_TIMEPRECISION=1ps",
               f"COCOTB_RESULTS_FILE={scratch / 'cocotb.xml'}"]
    started = time.monotonic()
    try:
        proc = subprocess.run(command, cwd=scratch, env={**os.environ,
            "PATH": str(envdir / "bin") + os.pathsep + os.environ["PATH"],
            "PYTHONPATH": str(root) + os.pathsep + str(ROOT)}, capture_output=True, text=True, timeout=90)
        returncode, output = proc.returncode, proc.stdout + proc.stderr
    except subprocess.TimeoutExpired as exc:
        returncode, output = None, (exc.stdout or b"").decode(errors="replace") + (exc.stderr or b"").decode(errors="replace")
    duration = time.monotonic() - started
    log = scratch / "run.log"; log.write_text(output)
    xml, trace = scratch / "cocotb.xml", scratch / "trace.fst"
    argv = [json.loads(line) for line in argv_log.read_text().splitlines()] if argv_log.exists() else []
    rows = [json.loads(line.split("M2_NVC_BATCH_JSON=", 1)[1]) for line in output.splitlines() if "M2_NVC_BATCH_JSON=" in line]
    ports = [json.loads(line.split("M2_NVC_PORTS_JSON=", 1)[1]) for line in output.splitlines() if "M2_NVC_PORTS_JSON=" in line]
    suite = ET.parse(xml).getroot().find("testsuite") if xml.exists() else None
    report = {"command": command, "duration_seconds": duration, "returncode": returncode,
              "tool_versions": versions, "tool_sha256": {"nvc": NVC_PIN, "fst2vcd": CONVERTER_PIN},
              "source_provenance": {"excerpt": {"bytes": 2502, "sha256": EXCERPT_PIN},
                  "committed_fst": {"bytes": 498, "sha256": TRACE_PIN}, "converted_vcd": {"bytes": 877, "sha256": VCD_PIN}},
              "frontend_argv": argv, "hashes": hashes, "makefile_sha256": _hash(makefile),
              "log_sha256": _hash(log), "xml_sha256": _hash(xml) if xml.exists() else None,
              "xml": {k: suite.get(k) for k in ("tests", "failures", "errors", "skipped")} if suite is not None else None,
              "trace": {"bytes": trace.stat().st_size, "sha256": _hash(trace)} if trace.exists() else None,
              "live": rows, "ports": ports}
    report_path = tmp_path / "checkpoint.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    print("M2_NVC_BATCH_REPORT=" + str(report_path))
    assert returncode == 0, f"first public batch failure preserved: {report_path}"
    assert [a[a.index("-a") + 1] for a in argv if "-a" in a] == [str(root / "parity_core.vhd"), str(wrappers / "parity_wrapper.vhdl")]
    runs = [a for a in argv if "-r" in a]
    assert len(runs) == 1 and "-e" in runs[0] and "--load" in runs[0]
    assert runs[0].index("-e") < runs[0].index("-r") < runs[0].index("--load")
    assert all(runs[0].count(f) == 1 and runs[0].index(f) > runs[0].index("-r") for f in
               ("--format=fst", "--wave=trace.fst", "--dump-arrays=2"))
    assert report["xml"] == {"tests": "1", "failures": "0", "errors": "0", "skipped": "0"}
    assert [r["time_ps"] for r in rows] == [5000, 15000] and len(ports) == 2
    assert trace.exists() and 0 < trace.stat().st_size <= 8_000_000
