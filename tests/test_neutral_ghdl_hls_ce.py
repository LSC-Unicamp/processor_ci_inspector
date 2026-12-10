"""Bounded native observation of the pinned riscv-hls synchronous CE interface.

This test establishes a CE request and its later state only. It does not
establish instruction execution, a bus transaction, or an ISA result.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cocotb_makefile_creator import create_neutral_cocotb_makefile
from neutral_input import load_inspector_inputs

BENCH_REVISION = "bc479527debe00bee704f16a86b2ae739114adad"
CORE_REVISION = "c2d40eb8ff6899b70f81cbb67690039c932a2c42"
SOURCE_NAMES = ("cpu_step_csr", "cpu_step", "write_reg")
SOURCE_PREFIX = "riscv-core/vivado/nexys4-ddr/nexys4-ddr.srcs/sources_1/bd/toplevel/ipshared/f547/hdl/vhdl/"
FLAGS = ["--std=08", "-fsynopsys", "-frelaxed"]

PROBE = '''import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, ReadOnly, RisingEdge


@cocotb.test()
async def observe_ce(dut):
    dut.rst_n.value = 0
    dut.core_ack.value = 0
    dut.core_data_in.value = 0
    cocotb.start_soon(Clock(dut.sys_clk, 10, unit="ns").start())
    for _ in range(4):
        await RisingEdge(dut.sys_clk)
        await ReadOnly()
    await FallingEdge(dut.sys_clk)
    dut.rst_n.value = 1

    first = None
    dropped = False
    next_request = None
    for cycle in range(80):
        await RisingEdge(dut.sys_clk)
        await ReadOnly()
        ce = int(dut.core_cyc.value)
        stb = int(dut.core_stb.value)
        assert ce == stb, "wrapper CE and strobe differ"
        assert int(dut.core_ack.value) == 0
        if ce:
            # The wrapper ORs the four byte-lane CE signals into core_cyc.
            # Its address is meaningful only during this enabled request.
            address = int(dut.core_addr.value)
            write = int(dut.core_we.value)
            select = int(dut.core_sel.value)
            dut._log.info("CE_REQUEST cycle=%d addr=0x%08x we=%d sel=0x%x ack=0", cycle, address, write, select)
            if first is None:
                first = (address, write, select)
                assert first == (0, 0, 15)
            elif dropped:
                next_request = (address, write, select)
                break
        elif first is not None:
            dropped = True
            dut._log.info("CE_DEASSERTED cycle=%d ack=0", cycle)
            break
        await FallingEdge(dut.sys_clk)
        if first is not None:
            # Stable before the next rising edge: the overlay captures this
            # value when read CE is active and holds it after CE falls.
            dut.core_data_in.value = 0x00000013

    assert first is not None, "no CE read request within 80 clocks"
    assert dropped or next_request is not None, "no CE deassertion or next request within 80 clocks"
    dut._log.info("CE_RESULT first=%s dropped=%s next=%s ack=0 read_data=0x00000013", first, dropped, next_request)
'''


def test_pinned_hls_ce_native_observation(tmp_path):
    cocotb = pytest.importorskip("cocotb")
    if cocotb.__version__ != "2.1.0":
        pytest.skip("this observation is pinned to Cocotb 2.1.0")
    ghdl_version = subprocess.check_output(["/usr/bin/ghdl", "--version"], text=True).splitlines()[0]
    if not ghdl_version.startswith("GHDL 6.0.0 "):
        pytest.skip("this observation is pinned to GHDL 6.0.0")
    bench = Path(os.environ.get("RVB_REPO", "/home/gabcro/Code/Processor_CI/RV-Bench"))
    core = bench / "cores/riscv-hls"
    legacy_path = bench / "config/cores/riscv-hls.json"
    wrapper = bench / "overlay/riscv-hls/wrappers/riscv-hls.vhd"
    if not all(path.exists() for path in (bench, core, legacy_path, wrapper)):
        pytest.skip("prepared RV-Bench riscv-hls checkout unavailable")
    assert subprocess.check_output(["git", "-C", str(bench), "rev-parse", "HEAD"], text=True).strip() == BENCH_REVISION
    assert subprocess.check_output(["git", "-C", str(core), "rev-parse", "HEAD"], text=True).strip() == CORE_REVISION
    legacy = json.loads(legacy_path.read_text(encoding="utf-8"))
    files = [SOURCE_PREFIX + name + ".vhd" for name in SOURCE_NAMES]
    assert legacy["files"] == files
    assert legacy["top_module"] == "cpu_step"
    assert legacy["language_version"] == "08"
    assert legacy["extra_flags"] == FLAGS[1:]
    assert all((core / name).is_file() for name in files)

    document = {
        "kind": "core-config", "schema_version": "1.1.0", "config_key": "riscv-hls",
        "name": legacy["name"], "folder": legacy["folder"],
        "repository": legacy["repository"], "source_revision": CORE_REVISION,
        "source_sets": {"files": files}, "elaboration": {"top": "cpu_step"},
        "tool_options": {"simulation": {"flags": {"ghdl": FLAGS}}},
    }
    config = tmp_path / "riscv-hls.json"
    config.write_text(json.dumps(document, indent=2), encoding="utf-8")
    (tmp_path / "hls_ce_probe.py").write_text(PROBE, encoding="utf-8")
    wrappers = tmp_path / "wrappers"
    wrappers.mkdir()
    (wrappers / wrapper.name).symlink_to(wrapper)
    inputs = load_inspector_inputs(
        config, source_root=core, source_revision=CORE_REVISION,
        frontend="ghdl", frontend_version="6.0.0", defaults={"timeout_seconds": 120},
    )
    assert inputs.simulation_sources == files
    makefile = create_neutral_cocotb_makefile(
        inputs, str(wrappers), str(tmp_path / "output"), str(core), False,
        frontend_path="/usr/bin/ghdl", cocotb_name="hls_ce_probe",
        makefile_path=tmp_path / "Makefile",
    )
    xml = tmp_path / "cocotb.xml"
    command = ["make", "-f", str(makefile), "regression", f"COCOTB_RESULTS_FILE={xml}"]
    env = {**os.environ, "PYTHONPATH": str(tmp_path)}
    result = subprocess.run(command, cwd=tmp_path, env=env, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120)
    (tmp_path / "attempt.log").write_text(result.stdout, encoding="utf-8")
    assert result.returncode == 0, f"{command!r}\n{result.stdout[-12000:]}"
    assert xml.is_file()
    assert "CE_RESULT" in result.stdout
