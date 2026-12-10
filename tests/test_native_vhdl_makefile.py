"""Inspector must use the simulation wrapper when both HDL variants exist."""
import os
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import cocotb_makefile_creator
import main
from language import identify_language


class NativeVhdlMakefileTests(unittest.TestCase):
    def test_missing_native_wrapper_and_unsupported_simulator_preserve_static_labels(self):
        for simulator, wrapper, expected in (
            (None, False, 'native VHDL wrapper is required'),
            ('unsupported', True, 'unsupported Inspector simulator'),
        ):
            with self.subTest(simulator=simulator, wrapper=wrapper), tempfile.TemporaryDirectory() as temp_dir:
                root = Path(temp_dir)
                source = root / 'core'
                source.mkdir()
                (source / 'core.vhd').write_text('entity core is end; architecture rtl of core is begin end;\n')
                wrappers = root / 'wrappers'
                wrappers.mkdir()
                if wrapper:
                    (wrappers / 'core.vhd').write_text('entity processorci_top is end;\n')
                output = root / 'output'
                label_path = output / 'core' / 'core_labels.json'
                label_path.parent.mkdir(parents=True)
                label_path.write_text(json.dumps({'core': {'language': 'VHDL', 'bits': 32}}))
                config = {
                    'files': ['core.vhd'], 'include_dirs': [], 'top_module': 'core',
                    'language_version': '08', 'extra_flags': [],
                }
                if simulator:
                    config['inspector_simulator'] = simulator
                with mock.patch.object(main, 'find_license_files', return_value=[]), mock.patch.object(
                    main, 'load_config', return_value=config,
                ), mock.patch.object(
                    main.subprocess, 'run', side_effect=AssertionError('compiler was invoked'),
                ) as run:
                    self.assertFalse(main._core_labeler_impl(
                        str(source), str(root / 'config'), str(output), str(wrappers), False,
                    ))
                run.assert_not_called()
                labels = json.loads(label_path.read_text())['core']
                self.assertEqual(labels['language'], 'VHDL')
                self.assertEqual(labels['bits'], 32)
                self.assertEqual(labels['forwarding']['execution']['state'], 'failed')
                self.assertIn(expected, labels['forwarding']['execution']['reason'])
                self.assertFalse(list(root.rglob('*.v')))

    def test_missing_named_nvc_backend_fails_before_compilation(self):
        with mock.patch.object(main.shutil, "which", return_value=None):
            with self.assertRaisesRegex(FileNotFoundError, "setup.sh nvc"):
                main._require_simulator({"inspector_simulator": "nvc"})
            main._require_simulator({})

    def test_named_nvc_backend_is_fixed_in_makefile(self):
        config = {
            "files": ["rtl/core.vhd"], "include_dirs": [],
            "language_version": "08", "extra_flags": ["-fsynopsys"],
            "inspector_simulator": "nvc",
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            wrappers = root / "wrappers"
            wrappers.mkdir()
            (wrappers / "core.vhd").write_text("entity processorci_top is end;\n")
            with mock.patch.object(cocotb_makefile_creator, "load_config", return_value=config):
                makefile = cocotb_makefile_creator.create_cocotb_makefile(
                    "core", "VHDL", str(root / "config"), str(wrappers),
                    str(root / "output"), str(root / "source"), False,
                )
            content = Path(makefile).read_text(encoding="utf-8")
            self.assertIn("SIM = nvc", content)
            self.assertIn("EXTRA_ARGS = --std=2008", content)
            self.assertNotIn("EXTRA_ARGS = -fsynopsys", content)

    def test_nvc_93c_requires_explicit_library_order(self):
        config = {
            "files": [
                {"file": "rtl/pkg.vhd", "library": "grlib"},
                {"file": "rtl/cpu.vhd", "library": "gaisler"},
            ],
            "include_dirs": [], "language_version": "93c",
            "extra_flags": [], "inspector_simulator": "nvc",
            "inspector_vhdl_lib_order": ["grlib", "gaisler"],
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            wrappers = root / "wrappers"
            wrappers.mkdir()
            (wrappers / "core.vhd").write_text("entity processorci_top is end;\n")
            with mock.patch.object(cocotb_makefile_creator, "load_config", return_value=config):
                makefile = cocotb_makefile_creator.create_cocotb_makefile(
                    "core", "VHDL", str(root / "config"), str(wrappers),
                    str(root / "output"), str(root / "source"), False,
                )
                content = Path(makefile).read_text(encoding="utf-8")
                self.assertIn("EXTRA_ARGS = --std=1993", content)
                self.assertIn("VHDL_LIB_ORDER = grlib gaisler", content)
                config["inspector_vhdl_lib_order"] = ["grlib"]
                with self.assertRaisesRegex(ValueError, "each configured VHDL library"):
                    cocotb_makefile_creator.create_cocotb_makefile(
                        "core", "VHDL", str(root / "config"), str(wrappers),
                        str(root / "output"), str(root / "source"), False,
                    )

    def test_ubuntu_ghdl_is_selected_without_path_guessing(self):
        config = {
            "files": ["rtl/core.vhd"], "include_dirs": [],
            "language_version": "08", "extra_flags": [],
            "inspector_simulator": "ghdl-ubuntu",
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            wrappers = root / "wrappers"
            wrappers.mkdir()
            (wrappers / "core.vhd").write_text("entity processorci_top is end;\n")
            with mock.patch.object(cocotb_makefile_creator, "load_config", return_value=config):
                makefile = cocotb_makefile_creator.create_cocotb_makefile(
                    "core", "VHDL", str(root / "config"), str(wrappers),
                    str(root / "output"), str(root / "source"), False,
                )
            content = Path(makefile).read_text(encoding="utf-8")
            self.assertIn("SIM = ghdl", content)
            self.assertIn("GHDL_BIN_DIR = /usr/bin", content)

    def test_language_detection_accepts_library_tagged_sources(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            source = Path(temp_dir) / "cpu.vhd"
            source.write_text("entity cpu is end; architecture rtl of cpu is begin end;\n")
            self.assertEqual(
                identify_language(temp_dir, {"files": [{"file": "cpu.vhd", "library": "gaisler"}]}),
                "VHDL",
            )

    def test_legacy_language_uses_configured_top_not_dependency_size_or_order(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "cpu.sv").write_text("module cpu; endmodule\n")
            (root / "dependency.v").write_text("module helper; endmodule\n" * 500)
            for files in (["dependency.v", "cpu.sv"], ["cpu.sv", "dependency.v"]):
                self.assertEqual(identify_language(temp_dir, {"files": files,
                                                             "top_module": "cpu"}),
                                 "SystemVerilog")

    def test_legacy_without_top_requires_one_available_language(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "cpu.vhd").write_text("entity cpu is end;\n")
            (root / "dependency.sv").write_text("module helper; endmodule\n" * 500)
            self.assertEqual(identify_language(temp_dir, {"files": ["cpu.vhd", "dependency.sv"]}),
                             "Unknown")
            self.assertEqual(identify_language(temp_dir, {"files": ["missing.vhd"]}), "Unknown")

    def test_generated_flat_config_uses_selected_simulator_rtl(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "generated.v").write_text("module cpu; endmodule\n")
            (root / "helper.sv").write_text("module helper; endmodule\n")
            config = {"pre_script": "generate-rtl", "top_module": "cpu",
                      "source_files": ["generator.scala"],
                      "files": ["generated.v"]}
            self.assertEqual(identify_language(temp_dir, config), "Verilog")
            config["files"] = ["helper.sv", "generated.v"]
            with self.assertLogs(level="WARNING") as messages:
                self.assertEqual(identify_language(temp_dir, config), "SystemVerilog")
            self.assertIn("mixes Verilog and SystemVerilog", messages.output[0])
            config["files"] = ["generated.v", "missing.sv"]
            with self.assertLogs(level="WARNING") as messages:
                self.assertEqual(identify_language(temp_dir, config), "Unknown")
            self.assertIn("unavailable", messages.output[0])

    def test_generated_framework_original_routes_by_selected_simulation_rtl(self):
        """Legacy generated routing follows the selected simulation RTL, not
        the framework-authored original sources, and keeps the no-flag defaults."""
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "generator.scala").write_text(
                "import spinal.core._\nclass Generator extends Component\n")
            for selected, language, simulator, version in (
                ("generated.v", "Verilog", "icarus", "2005"),
                ("generated.sv", "SystemVerilog", "verilator", "1800-2017"),
            ):
                with self.subTest(selected=selected):
                    (root / selected).write_text("module cpu; endmodule\n")
                    config = {
                        "pre_script": "generate-rtl", "top_module": "cpu",
                        "source_files": ["generator.scala"], "files": [selected],
                        "include_dirs": [], "language_version": version, "extra_flags": [],
                    }
                    self.assertEqual(identify_language(temp_dir, config), language)
                    with mock.patch.object(cocotb_makefile_creator, "load_config",
                                           return_value=config):
                        makefile = cocotb_makefile_creator.create_cocotb_makefile(
                            "core", language, str(root / "config"), str(root / "wrappers"),
                            str(root / "output"), str(root), False,
                        )
                    content = Path(makefile).read_text(encoding="utf-8")
                    self.assertIn(f"SIM ?= {simulator}", content)
                    self.assertIn(f"VERILOG_SOURCES += {root / selected}", content)
                    self.assertNotIn("generator.scala", content)

    def test_library_tagged_sources_and_distinct_wrapper_alias(self):
        config = {
            "files": [
                {"file": "rtl/pkg.vhd", "library": "grlib"},
                {"file": "rtl/cpu.vhd", "library": "gaisler"},
            ],
            "include_dirs": [], "top_module": "cpu",
            "language_version": "93c", "extra_flags": [],
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            wrappers = root / "wrappers"
            wrappers.mkdir()
            wrapper = wrappers / "core_wrapper.vhd"
            wrapper.write_text("entity processorci_top is end;\n")
            with mock.patch.object(cocotb_makefile_creator, "load_config", return_value=config):
                makefile = cocotb_makefile_creator.create_cocotb_makefile(
                    "core", "VHDL", str(root / "config"), str(wrappers),
                    str(root / "output"), str(root / "source"), False,
                )
            content = Path(makefile).read_text(encoding="utf-8")
            self.assertIn("VHDL_SOURCES_grlib +=", content)
            self.assertIn("VHDL_SOURCES_gaisler +=", content)
            self.assertIn(f"VHDL_SOURCES += {wrapper}", content)
            self.assertIn("RTL_LIBRARY ?= work", content)

    def test_vhdl_wrapper_uses_ghdl_and_excludes_sv_wrapper(self):
        config = {
            "files": ["rtl/core_pkg.vhd", "rtl/core.vhd"],
            "include_dirs": [],
            "top_module": "core",
            "language_version": "08",
            "extra_flags": ["-fsynopsys", "--latches"],
            "interface": {"memory_interface": "Dual"},
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            wrappers = root / "wrappers"
            wrappers.mkdir()
            (wrappers / "core.vhd").write_text("entity processorci_top is end;\n")
            (wrappers / "core.sv").write_text("module processorci_top; endmodule\n")
            with mock.patch.object(cocotb_makefile_creator, "load_config", return_value=config):
                makefile = cocotb_makefile_creator.create_cocotb_makefile(
                    "core", "VHDL", str(root / "config"), str(wrappers),
                    str(root / "output"), str(root / "source"), False,
                )

            content = Path(makefile).read_text(encoding="utf-8")
            self.assertIn("SIM ?= ghdl", content)
            self.assertIn("TOPLEVEL_LANG ?= vhdl", content)
            self.assertIn("GHDL_ARGS ?= --std=08 -fsynopsys", content)
            self.assertIn("export TWO_MEMORIES = True", content)
            self.assertIn(f"VHDL_SOURCES += {wrappers / 'core.vhd'}", content)
            self.assertNotIn("VERILOG_SOURCES", content)
            self.assertNotIn("--latches", content)

    @unittest.skipUnless(shutil.which("ghdl") and shutil.which("make"), "GHDL and make required")
    def test_generated_native_makefile_runs_cocotb(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "source"
            wrappers = root / "wrappers"
            source.mkdir()
            wrappers.mkdir()
            (source / "core.vhd").write_text(
                "entity core is end; architecture rtl of core is begin end;\n"
            )
            (wrappers / "core.vhd").write_text(
                "library ieee; use ieee.std_logic_1164.all;\n"
                "entity processorci_top is port(sys_clk : in std_logic); end;\n"
                "architecture rtl of processorci_top is begin end;\n"
            )
            (wrappers / "core.sv").write_text("module processorci_top; endmodule\n")
            (root / "smoke.py").write_text(
                "import cocotb\n"
                "@cocotb.test()\n"
                "async def smoke(dut):\n"
                "    assert dut._name.lower() == 'processorci_top'\n"
            )
            config = {
                "files": ["core.vhd"], "include_dirs": [],
                "top_module": "core", "language_version": "08", "extra_flags": [],
            }
            with mock.patch.object(cocotb_makefile_creator, "load_config", return_value=config):
                makefile = cocotb_makefile_creator.create_cocotb_makefile(
                    "core", "VHDL", str(root / "config"), str(wrappers),
                    str(root / "output"), str(source), False, "smoke",
                )
            env = os.environ.copy()
            env["PATH"] = f"{Path(sys.executable).parent}:{env.get('PATH', '')}"
            env["PYTHONPATH"] = str(root)
            completed = subprocess.run(
                ["make", "-f", str(makefile), "SIM=ghdl"], cwd=root, env=env,
                text=True, capture_output=True, check=False, timeout=60,
            )
            self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)


if __name__ == "__main__":
    unittest.main()
