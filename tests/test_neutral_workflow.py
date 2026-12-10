"""The normal CLI preserves neutral static labels when simulation cannot finish."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from src.neutral_workflow import source_revision


@pytest.fixture
def neutral_run(tmp_path):
    source = tmp_path / "prepared" / "checkout"
    source.mkdir(parents=True)
    (source / "selected.sv").write_text(
        "// SPDX-License-Identifier: Apache-2.0\nmodule cpu; endmodule\n",
        encoding="utf-8",
    )
    (source / "excluded.v").write_text("module cpu; endmodule\n", encoding="utf-8")
    (source / "include").mkdir()
    document = {
        "kind": "core-config", "schema_version": "1.1.0",
        "config_key": "sample", "name": "Sample", "folder": "checkout",
        "repository": "https://example.invalid/sample", "source_revision": "abc123",
        "source_sets": {
            "files": ["excluded.v"],
            "include_dirs": ["include"],
            "stages": {"simulation": {"exclude": ["excluded.v"], "include": ["selected.sv"]}},
        },
        "elaboration": {"top": "cpu"},
        "tool_options": {"simulation": {
            "defines": ["FEATURE=1"], "flags": {
                "verilator": ["-Wno-WIDTH"], "ghdl": ["--std=08"],
            },
        }},
    }
    config = tmp_path / "sample.json"
    config.write_text(json.dumps(document), encoding="utf-8")
    wrappers = tmp_path / "wrappers"
    internal = wrappers / "internal"
    internal.mkdir(parents=True)
    (wrappers / "sample.sv").write_text(
        "module processorci_top; cpu u_cpu(); endmodule\n", encoding="utf-8",
    )
    for name in ("ahblite_to_wishbone.sv", "axi4lite_to_wishbone.sv",
                 "axi4_to_wishbone.sv", "memory.hex"):
        (internal / name).touch()

    binaries = tmp_path / "bin"
    binaries.mkdir()
    frontend = binaries / "verilator"
    frontend.write_text(
        "#!/bin/sh\n"
        "case \"$1\" in\n"
        "  --version) echo 'Verilator 5.054 test fixture';;\n"
        "  -getenv) echo /unused;;\n"
        "  -cc) if [ -n \"$INSPECTOR_TEST_TRUNCATE\" ]; then\n"
        "         printf '{' > \"$INSPECTOR_TEST_TRUNCATE\"; exec sleep 15\n"
        "       fi; exit 7;;\n"
        "esac\n",
        encoding="utf-8",
    )
    frontend.chmod(0o755)
    cli = Path(__file__).resolve().parents[1] / "src" / "main.py"
    output = tmp_path / "labels"
    args = [
        sys.executable, str(cli), "--input-format", "neutral", "--frontend", "verilator",
        "--source-revision", "abc123", "-s", "sample", "-d", str(source.parent),
        "-c", str(config), "-t", str(wrappers), "-o", str(output),
    ]
    env = {**os.environ, "PATH": f"{binaries}:{Path(sys.executable).parent}:{os.environ['PATH']}"}
    report = output / "sample" / "sample_labels.json"
    return source, config, args, env, report


def test_cli_keeps_new_static_labels_and_actual_argv_after_compile_failure(neutral_run):
    source, _, args, env, report = neutral_run
    report.parent.mkdir(parents=True)
    report.write_text(json.dumps({"sample": {"main_hdl": "VHDL", "main_license": "MIT", "bits": 64}}))
    env["EXTRA_ARGS"] = "-GUNRESOLVED=1"

    result = subprocess.run(args, env=env, capture_output=True, text=True, timeout=15)
    assert result.returncode == 1, result.stdout + result.stderr
    labels = json.loads(report.read_text())["sample"]
    assert labels["main_hdl"] == "SystemVerilog"
    assert labels["main_license"] == "Apache-2.0"
    assert "bits" not in labels
    assert labels["analysis"]["state"] == "partial"
    assert labels["simulation"]["state"] == "failed"
    assert labels["inspection_input"]["source_revision"] == "abc123"
    assert labels["simulation"]["frontend_version"] == "Verilator 5.054 test fixture"
    compile_args = next(call["argv"] for call in labels["simulation"]["frontend_invocations"]
                        if call["argv"][1] == "-cc")
    assert str(source / "selected.sv") in compile_args
    assert str(source / "excluded.v") not in compile_args
    assert f"-I{source / 'include'}" in compile_args
    assert "-DFEATURE=1" in compile_args
    assert "-Wno-WIDTH" in compile_args
    assert "--std=08" not in compile_args
    assert "-GUNRESOLVED=1" not in compile_args


def test_missing_prepared_include_keeps_static_findings(neutral_run):
    source, _, args, env, report = neutral_run
    (source / "include").rmdir()

    result = subprocess.run(args, env=env, capture_output=True, text=True, timeout=15)
    assert result.returncode == 1, result.stdout + result.stderr
    labels = json.loads(report.read_text())["sample"]
    assert labels["main_hdl"] == "SystemVerilog"
    assert labels["main_license"] == "Apache-2.0"
    assert labels["simulation"]["phase"] == "input_resolution"
    assert "missing_include_dir" in labels["simulation"]["reason"]
    assert labels["simulation"]["frontend_invocations"] == []


def test_missing_generated_rtl_keeps_authored_framework_label(neutral_run):
    source, config, args, env, report = neutral_run
    document = json.loads(config.read_text())
    document["source_sets"]["source_files"] = ["Original.scala"]
    document["preparation"] = {"generator": {}}
    config.write_text(json.dumps(document))
    (source / "Original.scala").write_text(
        "// SPDX-License-Identifier: Apache-2.0\nimport spinal.core._\nclass Original extends Component"
    )
    (source / "selected.sv").unlink()

    result = subprocess.run(args, env=env, capture_output=True, text=True, timeout=15)
    assert result.returncode == 1, result.stdout + result.stderr
    labels = json.loads(report.read_text())["sample"]
    assert labels["main_hdl"] == "SpinalHDL"
    assert labels["generated_rtl"] is True
    assert labels["simulation_hdls"] == ["SystemVerilog"]
    assert labels["hdl_evidence"]["paths"] == ["Original.scala"]
    assert labels["main_license"] is None
    assert labels["other_licenses"] == ["Apache-2.0"]
    assert labels["license_evidence"]["source_revision"] == "abc123"
    assert not labels["license_evidence"]["scan_complete"]
    assert labels["license_evidence"]["source_headers"]["read_errors"] == {"selected.sv": "missing"}
    assert labels["simulation"]["phase"] == "input_resolution"
    assert "missing_source" in labels["simulation"]["reason"]


def test_cli_timeout_keeps_neutral_static_labels_and_killed_frontend_argv(neutral_run):
    _, config, args, env, report = neutral_run
    document = json.loads(config.read_text())
    document["execution"] = {"simulation": {
        "reason": "fixture timeout", "evidence_ref": "test_neutral_workflow.py",
        "review_target": "watchdog behavior", "timeout_seconds": 2,
    }}
    config.write_text(json.dumps(document))
    env["INSPECTOR_TEST_TRUNCATE"] = str(report)

    result = subprocess.run(args, env=env, capture_output=True, text=True, timeout=15)
    assert result.returncode == 1, result.stdout + result.stderr
    labels = json.loads(report.read_text())["sample"]
    assert labels["main_hdl"] == "SystemVerilog"
    assert labels["main_license"] == "Apache-2.0"
    assert labels["simulation"]["timeout_kind"] == "hard"
    assert labels["simulation"]["hard_timeout_seconds"] == 2
    assert labels["simulation"]["descendants_reaped"]
    assert any(call["argv"][1] == "-cc" for call in labels["simulation"]["frontend_invocations"])


def test_prepared_git_revision_ignores_other_checkout_and_rejects_parent(tmp_path, monkeypatch):
    def initialize(name):
        checkout = tmp_path / name
        checkout.mkdir()
        subprocess.run(["git", "-C", str(checkout), "init", "-q"], check=True)
        subprocess.run(
            ["git", "-C", str(checkout), "-c", "user.email=test@example.invalid",
             "-c", "user.name=Inspector", "commit", "-qm", name, "--allow-empty"],
            check=True,
        )
        revision = subprocess.check_output(
            ["git", "-C", str(checkout), "rev-parse", "HEAD"], text=True,
        ).strip()
        return checkout, revision

    checkout, revision = initialize("prepared")
    other_checkout, other_revision = initialize("other")
    monkeypatch.setenv("GIT_DIR", str(other_checkout / ".git"))
    monkeypatch.setenv("GIT_WORK_TREE", str(other_checkout))
    assert source_revision(checkout, None) == revision
    with pytest.raises(ValueError, match="expected"):
        source_revision(checkout, other_revision)

    nested_root = checkout / "subdir"
    nested_root.mkdir()
    with pytest.raises(ValueError, match="prepared archive requires"):
        source_revision(nested_root, None)
