"""One opt-in synthetic FST availability probe for the neutral Verilator path.

Run with FST_AUDIT=1 and Cocotb 2.1.0. Keep the pytest temporary directory
to inspect the generated Makefile, log, FST, and converted VCD.
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cocotb_makefile_creator import create_neutral_cocotb_makefile
from neutral_input import load_inspector_inputs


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


@pytest.mark.skipif(os.environ.get("FST_AUDIT") != "1", reason="opt-in simulator audit")
def test_neutral_verilator_fst_capture(tmp_path):
    for name in ("verilator", "fst2vcd", "make", "cocotb-config"):
        assert shutil.which(name), f"missing {name}"
    (tmp_path / "sample_core.sv").write_text(CORE)
    (tmp_path / "observe.py").write_text(OBSERVATION)
    wrappers = tmp_path / "wrappers"
    internal = wrappers / "internal"
    internal.mkdir(parents=True)
    (wrappers / "sample_wrapper.sv").write_text(WRAPPER)
    for name in ("ahblite_to_wishbone", "axi4lite_to_wishbone", "axi4_to_wishbone"):
        (internal / f"{name}.sv").write_text(f"module {name}; endmodule\n")
    (internal / "memory.hex").write_text("00000013\n")
    document = {
        "kind": "core-config", "schema_version": "1.1.0", "config_key": "sample",
        "name": "Sample", "folder": "sample", "repository": "https://example.invalid/sample",
        "source_revision": "abc123", "source_sets": {"files": ["sample_core.sv"]},
        "elaboration": {"top": "sample_core"},
    }
    config = tmp_path / "sample.json"
    config.write_text(json.dumps(document))
    inputs = load_inspector_inputs(
        config, source_root=tmp_path, source_revision="abc123", frontend="verilator",
        frontend_version=subprocess.check_output(["verilator", "--version"], text=True).strip(),
        defaults={"timeout_seconds": 30},
    )
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    makefile = create_neutral_cocotb_makefile(
        inputs, str(wrappers), str(tmp_path / "out"), str(tmp_path), False,
        frontend_path=shutil.which("verilator"), cocotb_name="observe",
        makefile_path=scratch / "Makefile",
    )
    # The neutral flag allowlist has no --trace-fst entry. Apply this single
    # diagnostic compile flag to the temporary exact Makefile projection.
    projection = Path(makefile).read_text()
    assert "COMPILE_ARGS := " in projection
    projection = projection.replace("COMPILE_ARGS := ", "COMPILE_ARGS := --trace-fst ", 1)
    Path(makefile).write_text(projection)
    env = {**os.environ, "PYTHONPATH": str(tmp_path)}
    command = ["make", "-f", makefile, "regression", "SIM_ARGS=--trace",
               "COCOTB_HDL_TIMEUNIT=1ns", "COCOTB_HDL_TIMEPRECISION=1ps",
               f"COCOTB_RESULTS_FILE={scratch / 'cocotb.xml'}"]
    completed = subprocess.run(command, cwd=scratch, env=env, text=True,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               timeout=120, check=False)
    (scratch / "run.log").write_text(completed.stdout)
    assert completed.returncode == 0, completed.stdout[-8000:]
    trace = scratch / "dump.fst"
    assert trace.is_file() and trace.stat().st_size > 0
    converted = subprocess.run(["fst2vcd", str(trace)], text=True,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               timeout=15, check=False)
    (scratch / "dump.vcd").write_text(converted.stdout)
    assert converted.returncode == 0, converted.stderr
    assert "$enddefinitions" in converted.stdout
