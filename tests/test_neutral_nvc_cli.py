"""The normal neutral CLI reaches native NVC analysis and retains static evidence."""

import json
import os
import subprocess
import sys
from pathlib import Path


def test_neutral_nvc_cli_records_analysis_failure_without_relabeling_vhdl(tmp_path):
    source = tmp_path / "prepared" / "checkout"
    source.mkdir(parents=True)
    rtl = source / "cpu.vhd"
    rtl.write_text(
        "-- SPDX-License-Identifier: Apache-2.0\n"
        "entity cpu is end entity cpu;\n"
        "architecture rtl of cpu is begin end architecture rtl;\n",
        encoding="utf-8",
    )
    config = tmp_path / "sample.json"
    config.write_text(json.dumps({
        "kind": "core-config", "schema_version": "1.1.0",
        "config_key": "sample", "name": "Sample", "folder": "checkout",
        "repository": "https://example.invalid/sample", "source_revision": "abc123",
        "source_sets": {"files": ["cpu.vhd"]},
        "elaboration": {"top": "cpu"},
        "tool_options": {"simulation": {"flags": {"nvc": ["--std=2008", "--relaxed"]}}},
    }), encoding="utf-8")
    wrappers = tmp_path / "wrappers"
    wrappers.mkdir()
    wrapper = wrappers / "sample.vhdl"
    wrapper.write_text(
        "entity processorci_top is end entity processorci_top;\n"
        "architecture rtl of processorci_top is begin\n"
        "  u_cpu : entity work.cpu;\n"
        "end architecture rtl;\n",
        encoding="utf-8",
    )
    binaries = tmp_path / "bin"
    binaries.mkdir()
    fake_nvc = binaries / "nvc"
    fake_nvc.write_text(
        "#!/bin/sh\n"
        "if [ \"$1\" = --version ]; then echo 'NVC 1.23.1 test fixture'; exit 0; fi\n"
        "for arg in \"$@\"; do\n"
        "  if [ \"$arg\" = -a ]; then echo 'fixture NVC analysis failed' >&2; exit 7; fi\n"
        "done\n"
        "exit 8\n",
        encoding="utf-8",
    )
    fake_nvc.chmod(0o755)

    output = tmp_path / "labels"
    cli = Path(__file__).resolve().parents[1] / "src" / "main.py"
    result = subprocess.run([
        sys.executable, str(cli), "--input-format", "neutral", "--frontend", "nvc",
        "--source-revision", "abc123", "-s", "sample", "-d", str(source.parent),
        "-c", str(config), "-t", str(wrappers), "-o", str(output),
    ], env={**os.environ, "PATH": f"{binaries}:{Path(sys.executable).parent}:{os.environ['PATH']}"},
        capture_output=True, text=True, timeout=15)

    assert result.returncode == 1, result.stdout + result.stderr
    labels = json.loads((output / "sample" / "sample_labels.json").read_text())["sample"]
    assert labels["main_hdl"] == "VHDL"
    assert labels["simulation_hdls"] == ["VHDL"]
    assert labels["hdl_evidence"]["source_role"] == "simulation_direct_rtl"
    assert labels["hdl_evidence"]["paths"] == ["cpu.vhd"]
    assert labels["main_license"] == "Apache-2.0"
    assert labels["analysis"]["state"] == "partial"
    simulation = labels["simulation"]
    assert simulation["phase"] == "simulation"
    assert simulation["state"] == "failed"
    assert simulation["frontend_path"] == str(fake_nvc)
    assert simulation["frontend_version"] == "NVC 1.23.1 test fixture"
    assert "fixture NVC analysis failed" in result.stderr
    assert "--work=work:sim_build/work" in result.stdout
    calls = [call["argv"] for call in simulation["frontend_invocations"]]
    analysed = [argv for argv in calls if "-a" in argv]
    assert len(analysed) == 1
    assert analysed[0][0] == str(fake_nvc)
    assert analysed[0][1:5] == ["--std=2008", "--work=work:sim_build/work", "-L", "sim_build"]
    assert analysed[0][analysed[0].index("-a") + 1] == str(rtl)
    assert "--relaxed" in analysed[0]
    assert str(wrapper) not in analysed[0]
    assert not any(arg.endswith((".v", ".sv")) for arg in analysed[0])
