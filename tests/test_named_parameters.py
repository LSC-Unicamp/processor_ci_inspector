"""Named presets must reach the actual Inspector simulation frontends."""
import sys
from pathlib import Path
from unittest import mock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import cocotb_makefile_creator
import simulate


def test_verilog_named_top_parameters_select_verilator(tmp_path):
    config = {
        "files": ["core.v"], "include_dirs": [], "top_module": "core",
        "language_version": "2005", "extra_flags": ["-GWIDTH=16"],
        "rvbench_verilog_top_params": {"WIDTH": "16"},
    }
    output = tmp_path / "output"
    with mock.patch.object(cocotb_makefile_creator, "load_config", return_value=config):
        path = cocotb_makefile_creator.create_cocotb_makefile(
            "core", "Verilog", str(tmp_path / "config"), str(tmp_path / "wrappers"),
            str(output), str(tmp_path / "source"), False,
        )
    makefile = Path(path).read_text()
    assert "SIM ?= verilator" in makefile
    assert "-GWIDTH=16" in makefile
    assert "TOPLEVEL = core" in makefile


def test_generated_verilog_uses_legacy_makefile_default(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "generated.v").write_text("module core; endmodule\n", encoding="utf-8")
    config = {
        "pre_script": "generate-rtl", "files": ["generated.v"], "include_dirs": [],
        "top_module": "core", "language_version": "2005",
    }
    with mock.patch.object(cocotb_makefile_creator, "load_config", return_value=config):
        path = cocotb_makefile_creator.create_cocotb_makefile(
            "core", "Verilog", str(tmp_path / "config"), str(tmp_path / "wrappers"),
            str(tmp_path / "output"), str(source), False,
        )
    makefile = Path(path).read_text()
    assert "SIM ?= icarus" in makefile
    assert f"VERILOG_SOURCES += {source / 'generated.v'}" in makefile
    assert "TOPLEVEL = core" in makefile


def test_legacy_vhdl_generic_uses_native_ghdl_wrapper(tmp_path):
    wrappers = tmp_path / "wrappers"
    wrappers.mkdir()
    (wrappers / "core.vhd").write_text(
        "entity processorci_top is generic (WIDTH : integer := 4); end;\n"
        "architecture rtl of processorci_top is begin\n"
        "u_core: entity work.core generic map (WIDTH => WIDTH);\nend;\n",
        encoding="utf-8",
    )
    config = {
        "files": ["core.vhd"], "include_dirs": [], "top_module": "core",
        "language_version": "08", "extra_flags": [],
        "rvbench_vhdl_generics": {"WIDTH": "9"},
    }
    with mock.patch.object(cocotb_makefile_creator, "load_config", return_value=config):
        path = cocotb_makefile_creator.create_cocotb_makefile(
            "core", "VHDL", str(tmp_path / "config"), str(wrappers),
            str(tmp_path / "output"), str(tmp_path / "source"), False,
        )
    makefile = Path(path).read_text()
    assert "SIM ?= ghdl" in makefile
    assert "override SIM_ARGS += -gWIDTH=9" in makefile
    assert f"VHDL_SOURCES += {wrappers / 'core.vhd'}" in makefile
    assert "VERILOG_SOURCES" not in makefile


def test_standalone_simulator_rejects_vhdl_without_conversion(tmp_path):
    source = tmp_path / "core" / "core.vhd"
    source.parent.mkdir()
    source.write_text("entity core is end;", encoding="utf-8")
    config_dir = tmp_path / "config"
    config_dir.mkdir()
    (config_dir / "core.json").write_text('{"files": ["core.vhd"]}', encoding="utf-8")
    wrapper_dir = tmp_path / "rtl"
    wrapper_dir.mkdir()
    (wrapper_dir / "core.sv").write_text("module core; endmodule", encoding="utf-8")
    with mock.patch.object(simulate, "PROCESSADOR_BASE", tmp_path), mock.patch.object(
        simulate, "CONFIG_DIR", config_dir,
    ), mock.patch.object(simulate, "RTL_DIR", wrapper_dir), mock.patch.object(
        simulate.sys, "argv", ["simulate.py", "core"],
    ), mock.patch.object(simulate.subprocess, "run") as run:
        with pytest.raises(ValueError, match="native VHDL simulation requires"):
            simulate.main()
    run.assert_not_called()
