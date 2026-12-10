"""One pinned ORCA native GHDL/Cocotb preflight; keeps simulator artifacts in basetemp."""

import json
import os
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cocotb_makefile_creator import create_neutral_cocotb_makefile
from neutral_input import load_inspector_inputs

BENCH_REVISION = "bc479527debe00bee704f16a86b2ae739114adad"
CORE_REVISION = "0117900aefe71c1faf6d55d4d791b49a21aa32db"
FLAGS = ["--std=08", "-frelaxed", "-Wno-hide"]

PROBE = '''import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, ReadOnly, RisingEdge


def known(signal):
    try:
        return int(signal.value)
    except ValueError:
        return None


@cocotb.test()
async def observe_orca(dut):
    dut.rst_n.value = 0
    dut.core_ack.value = 0
    dut.core_data_in.value = 0x00000013
    dut.data_mem_ack.value = 0
    dut.data_mem_data_in.value = 0
    cocotb.start_soon(Clock(dut.sys_clk, 10, unit="ns").start())
    for _ in range(4):
        await RisingEdge(dut.sys_clk)
        await ReadOnly()
    dut._log.info("RESET_HELD rst_n=0 core_cyc=%s core_stb=%s", known(dut.core_cyc), known(dut.core_stb))
    await FallingEdge(dut.sys_clk)
    dut.rst_n.value = 1
    dut._log.info("RESET_RELEASED rst_n=1")

    first = None
    for cycle in range(80):
        await RisingEdge(dut.sys_clk)
        await ReadOnly()
        cyc, stb = known(dut.core_cyc), known(dut.core_stb)
        if cyc == 1 and stb == 1:
            # Address and selectors are sampled only during an active request.
            first = (known(dut.core_addr), known(dut.core_we), known(dut.core_sel))
            dut._log.info("INSTR_REQUEST cycle=%d addr=%s we=%s sel=%s ack=0", cycle, *first)
            assert first == (0, 0, 15), "unexpected first instruction request"
            break
    assert first is not None, "no known active instruction request in 80 cycles"
'''


def test_pinned_orca_native_preflight(tmp_path):
    if os.environ.get("RUN_PINNED_ORCA_GHDL") != "1":
        pytest.skip("set RUN_PINNED_ORCA_GHDL=1 to run the pinned real-core preflight")
    cocotb = pytest.importorskip("cocotb")
    assert cocotb.__version__ == "2.1.0"
    assert subprocess.check_output(["/usr/bin/ghdl", "--version"], text=True).startswith("GHDL 6.0.0 ")
    bench = Path(os.environ.get("RVB_REPO", "/home/gabcro/Code/Processor_CI/RV-Bench"))
    core = bench / "cores/ORCA"
    legacy_path = bench / "config/cores/ORCA.json"
    wrapper = bench / "overlay/ORCA/wrappers/ORCA.vhd"
    assert subprocess.check_output(["git", "-C", str(bench), "rev-parse", "HEAD"], text=True).strip() == BENCH_REVISION
    assert subprocess.check_output(["git", "-C", str(core), "rev-parse", "HEAD"], text=True).strip() == CORE_REVISION
    legacy = json.loads(legacy_path.read_text(encoding="utf-8"))
    files = legacy["files"]
    assert len(files) == 23 and len(set(files)) == 23
    assert legacy["top_module"] == "orca"
    assert legacy["inspector_simulator"] == "ghdl-ubuntu"
    assert legacy["language_version"] == "08" and legacy["extra_flags"] == FLAGS[1:]
    assert all((core / name).is_file() for name in files)
    assert "entity processorci_top is" in wrapper.read_text(encoding="utf-8")

    document = {
        "kind": "core-config", "schema_version": "1.1.0", "config_key": "ORCA",
        "name": legacy["name"], "folder": legacy["folder"],
        "repository": legacy["repository"], "source_revision": CORE_REVISION,
        "source_sets": {"files": [{"file": name, "library": "work"} for name in files]},
        "elaboration": {"top": legacy["top_module"]},
        "tool_options": {"simulation": {"flags": {"ghdl": FLAGS}}},
    }
    config = tmp_path / "ORCA.json"
    config.write_text(json.dumps(document, indent=2), encoding="utf-8")
    (tmp_path / "orca_probe.py").write_text(PROBE, encoding="utf-8")
    wrappers = tmp_path / "wrappers"
    wrappers.mkdir()
    (wrappers / wrapper.name).symlink_to(wrapper)
    inputs = load_inspector_inputs(
        config, source_root=core, source_revision=CORE_REVISION,
        frontend="ghdl", frontend_version="6.0.0", defaults={"timeout_seconds": 120},
    )
    assert inputs.simulation_sources == files
    assert inputs.raw["vhdl_libraries"] == dict.fromkeys(files, "work")
    assert inputs.raw["tool_options"]["flags"] == FLAGS
    makefile = create_neutral_cocotb_makefile(
        inputs, str(wrappers), str(tmp_path / "output"), str(core), False,
        frontend_path="/usr/bin/ghdl", cocotb_name="orca_probe", makefile_path=tmp_path / "Makefile",
    )
    xml = tmp_path / "cocotb.xml"
    command = ["make", "-f", str(makefile), "regression", f"COCOTB_RESULTS_FILE={xml}"]
    env = {**os.environ, "PYTHONPATH": str(tmp_path)}
    result = subprocess.run(command, cwd=tmp_path, env=env, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120)
    (tmp_path / "attempt.log").write_text(result.stdout, encoding="utf-8")
    assert result.returncode == 0, f"{command!r}\n{result.stdout[-12000:]}"
    assert ElementTree.parse(xml).getroot().attrib["failures"] == "0"
    assert "INSTR_REQUEST" in result.stdout
