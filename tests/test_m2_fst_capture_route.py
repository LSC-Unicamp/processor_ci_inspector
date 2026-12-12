"""Bounded M2-OBS FST capture-route checkpoint on the neutral Verilator path.

The accepted audit fixture (tests/test_fst_capture_audit.py) needed a manual
scratch Makefile injection because the neutral stage allowlist excluded
``--trace-fst``. This file owns the bounded route: ``--trace-fst`` travels
only through the schema-supported neutral input
(``tool_options.simulation.flags.verilator``) into ``COMPILE_ARGS``, and the
generated Makefile is never rewritten. The simulator checkpoint is one small
opt-in synthetic build (M2_FST_ROUTE=1) pinned to Verilator 5.054 and
Cocotb 2.1.0; the malformed-option fixture fails closed without any
simulator. Alias identity, unknown masks, delta-phase equivalence, GHW
parity and reader selection/fallback remain open; this is not M2-OBS
closure and builds no waveform parser.
"""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cocotb_makefile_creator import create_neutral_cocotb_makefile
from neutral_input import load_inspector_inputs

# Byte-identical to the accepted audit fixture constants in
# tests/test_fst_capture_audit.py (CORE/WRAPPER/OBSERVATION).
CORE = """\
module sample_core (
  input logic clk, rst,
  input logic [7:0] data_in,
  output logic [7:0] data_out
);
  logic [7:0] internal_word;
  logic [7:0] words [0:1];
  always_ff @(posedge clk) begin
    if (rst) begin
      internal_word <= 8'h00;
      words[0] <= 8'h00;
      words[1] <= 8'h55;
    end else begin
      internal_word <= data_in;
      words[0] <= data_in;
      words[1] <= ~data_in;
    end
  end
  assign data_out = internal_word;
endmodule
"""

WRAPPER = """\
module processorci_top (
  input logic sys_clk, sys_rst,
  input logic [7:0] data_in,
  output logic [7:0] data_out
);
  sample_core u_core (
    .clk(sys_clk), .rst(sys_rst), .data_in(data_in), .data_out(data_out)
  );
endmodule
"""

OBSERVATION = """\
import cocotb
from cocotb.triggers import Timer, ReadOnly

@cocotb.test()
async def observe(dut):
    dut.sys_clk.value = 0
    dut.sys_rst.value = 1
    dut.data_in.value = 0
    await Timer(5, unit="ns")
    dut.sys_clk.value = 1
    await ReadOnly()
    dut._log.info("CHECK reset time=%s clk=%s rst=%s in=%s out=%s internal=%s word0=%s word1=%s",
                  cocotb.utils.get_sim_time(unit="ps"), dut.sys_clk.value,
                  dut.sys_rst.value, dut.data_in.value, dut.data_out.value,
                  dut.u_core.internal_word.value, dut.u_core.words[0].value,
                  dut.u_core.words[1].value)
    await Timer(5, unit="ns")
    dut.sys_clk.value = 0
    dut.sys_rst.value = 0
    dut.data_in.value = 0xA3
    await Timer(5, unit="ns")
    dut.sys_clk.value = 1
    await ReadOnly()
    dut._log.info("CHECK transition time=%s clk=%s rst=%s in=%s out=%s internal=%s word0=%s word1=%s",
                  cocotb.utils.get_sim_time(unit="ps"), dut.sys_clk.value,
                  dut.sys_rst.value, dut.data_in.value, dut.data_out.value,
                  dut.u_core.internal_word.value, dut.u_core.words[0].value,
                  dut.u_core.words[1].value)
    assert int(dut.data_out.value) == 0xA3
    assert int(dut.u_core.words[0].value) == 0xA3
    assert int(dut.u_core.words[1].value) == 0x5C
"""


def _document(trace_fst=True):
    document = {
        "kind": "core-config", "schema_version": "1.1.0", "config_key": "sample",
        "name": "Sample", "folder": "sample", "repository": "https://example.invalid/sample",
        "source_revision": "abc123", "source_sets": {"files": ["sample_core.sv"]},
        "elaboration": {"top": "sample_core"},
    }
    if trace_fst:
        # The schema-supported neutral route: tool_options.simulation.flags is
        # a frontend-keyed array of nonempty strings in core-config/v1.1.
        document["tool_options"] = {"simulation": {"flags": {"verilator": ["--trace-fst"]}}}
    return document


def _load(tmp_path, document):
    configuration = tmp_path / "sample.json"
    configuration.write_text(json.dumps(document), encoding="utf-8")
    return load_inspector_inputs(
        configuration, source_root=tmp_path, source_revision="abc123", frontend="verilator",
        frontend_version=subprocess.check_output(["verilator", "--version"], text=True).strip(),
        defaults={"timeout_seconds": 30},
    )


def _wrappers(tmp_path):
    wrappers = tmp_path / "wrappers"
    internal = wrappers / "internal"
    internal.mkdir(parents=True, exist_ok=True)
    (wrappers / "sample_wrapper.sv").write_text(WRAPPER, encoding="utf-8")
    for name in ("ahblite_to_wishbone", "axi4lite_to_wishbone", "axi4_to_wishbone"):
        (internal / f"{name}.sv").write_text(f"module {name}; endmodule\n", encoding="utf-8")
    (internal / "memory.hex").write_text("00000013\n", encoding="utf-8")
    return wrappers


def _capturing_launcher(selected, log):
    """Record each frontend argv then exec the real tool, as in
    tests/test_neutral_makefile.py."""
    executable = log.parent / "captured-verilator"
    executable.write_text(
        f"#!{sys.executable}\n"
        "import json, os, sys\n"
        f"with open({str(log)!r}, 'a', encoding='utf-8') as entries:\n"
        "    entries.write(json.dumps(sys.argv[1:]) + '\\n')\n"
        f"os.execv({selected!r}, [{selected!r}, *sys.argv[1:]])\n",
        encoding="utf-8",
    )
    executable.chmod(0o755)
    return executable


def test_malformed_trace_fst_option_fails_closed_before_makefile(tmp_path):
    """The newly allowed route is the exact token only; a value-carrying
    variant fails closed before any Makefile or output directory exists."""
    document = _document()
    document["tool_options"]["simulation"]["flags"]["verilator"] = ["--trace-fst=1"]
    (tmp_path / "sample_core.sv").touch()
    wrappers = tmp_path / "wrappers"
    wrappers.mkdir()
    (wrappers / "sample_wrapper.sv").write_text(
        "module processorci_top(input logic sys_clk); sample_core u_core(); endmodule\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match=r"unsupported neutral verilator simulation flag: '--trace-fst=1'"):
        create_neutral_cocotb_makefile(
            _load(tmp_path, document), str(wrappers), str(tmp_path / "output"),
            str(tmp_path), False, frontend_path=sys.executable,
        )
    assert not (tmp_path / "output").exists()
    assert list(tmp_path.rglob("Makefile")) == []


def _vcd_events(text):
    """Yield (time, identifier, value) change events plus initial dump values.

    Only the minimal reconstruction the reader contract audit performed:
    scope-var mapping and settled values per timestamp. No phase, delta or
    unknown-mask semantics are recovered.
    """
    paths, stack = {}, []
    events, current, in_dumpvars = [], 0, False
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("$scope"):
            stack.append(line.split()[2])
        elif line.startswith("$upscope"):
            stack.pop()
        elif line.startswith("$var"):
            _, _, _width, ident, name, _rest = line.split(maxsplit=5)
            paths[ident] = ".".join([*stack, name])
        elif line.startswith("#"):
            current = int(line[1:])
        elif line == "$dumpvars":
            in_dumpvars = True
        elif line == "$end":
            in_dumpvars = False
        elif in_dumpvars or re.fullmatch(r"[01xXzZ][^\s]+|b[0-9a-fA-FxXzZ]+ [^\s]+", line):
            if line.startswith("b"):
                bits, ident = line[1:].split()
                events.append((current, ident, bits))
            else:
                events.append((current, line[1:], line[0]))
    return paths, events


def _value_at(events, ident, time):
    value = None
    for event_time, event_ident, event_value in events:
        if event_ident != ident:
            continue
        if event_time > time:
            break
        value = event_value
    return value


@pytest.mark.skipif(os.environ.get("M2_FST_ROUTE") != "1",
                    reason="opt-in synthetic Verilator/Cocotb route checkpoint")
def test_neutral_trace_fst_route_builds_real_fst(tmp_path):
    for name in ("verilator", "fst2vcd", "make", "cocotb-config"):
        assert shutil.which(name), f"missing {name}"
    verilator_version = subprocess.check_output(["verilator", "--version"], text=True).strip()
    cocotb_version = subprocess.check_output(["cocotb-config", "--version"], text=True).strip()
    assert verilator_version.startswith("Verilator 5.054"), verilator_version
    assert cocotb_version == "2.1.0", cocotb_version

    (tmp_path / "sample_core.sv").write_text(CORE, encoding="utf-8")
    (tmp_path / "observe.py").write_text(OBSERVATION, encoding="utf-8")
    wrappers = _wrappers(tmp_path)
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    argv_log = scratch / "argv.jsonl"

    makefile = create_neutral_cocotb_makefile(
        _load(tmp_path, _document()), str(wrappers), str(tmp_path / "out"), str(tmp_path), False,
        frontend_path=_capturing_launcher(shutil.which("verilator"), argv_log),
        cocotb_name="observe", makefile_path=scratch / "Makefile",
    )
    projection = Path(makefile).read_text(encoding="utf-8")
    compile_line = next(line for line in projection.splitlines()
                        if line.startswith("COMPILE_ARGS := "))
    # The neutral projection itself carries the flag exactly once; nothing is
    # injected afterwards and make must not rewrite the file either.
    assert compile_line.count("--trace-fst") == 1
    assert compile_line.count("--trace ") == 1

    env = {**os.environ, "PYTHONPATH": str(tmp_path)}
    completed = subprocess.run(
        ["make", "-f", makefile, "regression", "SIM_ARGS=--trace",
         "COCOTB_HDL_TIMEUNIT=1ns", "COCOTB_HDL_TIMEPRECISION=1ps",
         f"COCOTB_RESULTS_FILE={scratch / 'cocotb.xml'}"],
        cwd=scratch, env=env, text=True, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, timeout=120, check=False,
    )
    (scratch / "run.log").write_text(completed.stdout, encoding="utf-8")
    assert completed.returncode == 0, completed.stdout[-8000:]
    assert Path(makefile).read_text(encoding="utf-8") == projection
    assert "Initialized cocotb v2.1.0" in completed.stdout
    assert "TESTS=1 PASS=1 FAIL=0 SKIP=0" in completed.stdout

    # Exact captured frontend argv: the one -cc compile invocation.
    entries = [json.loads(line) for line in
               argv_log.read_text(encoding="utf-8").splitlines()]
    argv = next(command for command in entries if "-cc" in command)
    assert argv[argv.index("--top-module") + 1] == "processorci_top"
    assert argv.count("--trace-fst") == 1
    for flag in ("--trace", "--trace-structs", "--trace-underscore", "-DSIMULATION"):
        assert flag in argv, flag
    sources = [str(tmp_path / "sample_core.sv"),
               *(str(wrappers / "internal" / name) for name in
                 ("ahblite_to_wishbone.sv", "axi4lite_to_wishbone.sv", "axi4_to_wishbone.sv")),
               str(wrappers / "sample_wrapper.sv")]
    ordered = [arg for arg in argv if arg in set(sources)]
    assert ordered == sources
    assert argv[-1].replace("\\", "/").endswith("/lib/verilator/verilator.cpp")

    trace = scratch / "dump.fst"
    assert trace.is_file() and trace.stat().st_size > 0
    converted = subprocess.run(["fst2vcd", str(trace)], text=True,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               timeout=15, check=False)
    (scratch / "dump.vcd").write_text(converted.stdout, encoding="utf-8")
    assert converted.returncode == 0, converted.stderr
    vcd = converted.stdout
    assert "$enddefinitions" in vcd and re.search(r"\$timescale\s+1ps", vcd)

    # Source/array visibility: internal register and both unpacked elements.
    paths, events = _vcd_events(vcd)

    def single_id(path):
        found = [ident for ident, declared in paths.items() if declared == path]
        assert len(found) == 1, (path, found)
        return found[0]

    def single_suffix_id(suffix):
        found = [ident for ident, path in paths.items()
                 if path.split(".")[-1] == suffix and path.startswith("processorci_top")]
        assert len(found) == 1, (suffix, found)
        return found[0]

    ids = {
        "clk": single_id("processorci_top.sys_clk"),
        "rst": single_id("processorci_top.sys_rst"),
        "in": single_id("processorci_top.data_in"),
        "out": single_id("processorci_top.data_out"),
        "internal": single_suffix_id("internal_word"),
        "word0": single_suffix_id("words[0]"),
        "word1": single_suffix_id("words[1]"),
    }
    assert "sv_array" in vcd

    # Two ReadOnly checkpoints: live Cocotb values equal the settled FST
    # values at the aligned timestamps (agreement, not phase equivalence).
    checks = re.findall(
        r"CHECK (\w+) time=([\d.]+) clk=(\d) rst=(\d) in=([0-9a-fA-F]+) out=([0-9a-fA-F]+)"
        r" internal=([0-9a-fA-F]+) word0=([0-9a-fA-F]+) word1=([0-9a-fA-F]+)",
        completed.stdout,
    )
    assert [(kind, time) for kind, time, *_ in checks] == [("reset", "5000.0"), ("transition", "15000.0")]
    for (kind, time, clk, rst, data_in, data_out, internal, word0, word1), stamp in zip(
            checks, (5000, 15000)):
        observed = {field: _value_at(events, ident, stamp) for field, ident in ids.items()}
        assert observed["clk"] == clk and observed["rst"] == rst
        for field, logged in (("in", data_in), ("out", data_out), ("internal", internal),
                              ("word0", word0), ("word1", word1)):
            assert observed[field] == logged, (kind, field, observed[field], logged)