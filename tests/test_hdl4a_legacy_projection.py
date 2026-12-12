"""HDL-4A report consumer boundary: neutral main_hdl and legacy language."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from scripts.compare_reference_csv import evaluate
from scripts.inspect_static import main as inspect_static


@pytest.mark.parametrize(
    ("labels", "expected", "status", "path"),
    [
        ({"language": "Verilog"}, "Verilog", "match", "language"),
        ({"main_hdl": "Verilog"}, "Verilog", "match", "main_hdl"),
        ({"main_hdl": "SpinalHDL", "language": "SystemVerilog"},
         "SpinalHDL", "match", "main_hdl"),
        ({"main_hdl": None, "language": "Verilog"},
         "Verilog", "unavailable", None),
    ],
    ids=["legacy-only", "neutral-only", "main-precedes-legacy", "null-no-fallback"],
)
def test_csv_consumer_projection(tmp_path, labels, expected, status, path):
    reports = tmp_path / "reports" / "sample"
    reports.mkdir(parents=True)
    (reports / "sample_labels.json").write_text(
        json.dumps({"sample": labels}), encoding="utf-8"
    )
    reference = tmp_path / "reference.csv"
    reference.write_text(f"config,hdl\nsample,{expected}\n", encoding="utf-8")
    field = evaluate(reference, reports.parent)["results"][0]["fields"]["hdl"]
    assert field["status"] == status
    assert field.get("report_path") == path


def _prepared_core(tmp_path):
    source = tmp_path / "checkout"
    source.mkdir()
    (source / "Original.scala").write_text(
        "import spinal.core._\nclass Original extends Component\n", encoding="utf-8"
    )
    (source / "selected.sv").write_text("module cpu; endmodule\n", encoding="utf-8")
    config = tmp_path / "sample.json"
    config.write_text(json.dumps({
        "kind": "core-config", "schema_version": "1.1.0",
        "config_key": "sample", "name": "Sample", "folder": "checkout",
        "repository": "https://example.invalid/sample", "source_revision": "abc123",
        "source_sets": {"files": ["selected.sv"], "source_files": ["Original.scala"]},
        "preparation": {"generator": {}}, "elaboration": {"top": "cpu"},
    }), encoding="utf-8")
    return source, config


def test_saved_generated_report_keeps_original_separate_from_simulation(tmp_path):
    source, config = _prepared_core(tmp_path)
    reports = tmp_path / "reports"
    argv = ["--config", str(config), "--source-root", str(source),
            "--source-revision", "abc123", "--frontend", "verilator",
            "--frontend-version", "5.054", "--reports-dir", str(reports)]
    assert inspect_static(argv) == 0
    first = (reports / "sample" / "sample_labels.json").read_bytes()
    labels = json.loads(first)["sample"]
    assert labels["main_hdl"] == "SpinalHDL"
    assert labels["hdl_status"] == "detected"
    assert labels["generated_rtl"] is True
    assert labels["simulation_hdls"] == ["SystemVerilog"]
    assert labels["hdl_evidence"]["source_role"] == "authored_original"
    assert "language" not in labels
    second_reports = tmp_path / "second"
    argv[-1] = str(second_reports)
    assert inspect_static(argv) == 0
    assert first == (second_reports / "sample" / "sample_labels.json").read_bytes()


def test_missing_frontend_keeps_static_original_label_and_clears_stale_language(tmp_path):
    source, config = _prepared_core(tmp_path)
    reports = tmp_path / "reports"
    report = reports / "sample" / "sample_labels.json"
    report.parent.mkdir(parents=True)
    report.write_text(json.dumps({"sample": {"main_hdl": "Verilog",
                                             "language": "Verilog"}}), encoding="utf-8")
    cli = Path(__file__).resolve().parents[1] / "src" / "main.py"
    env = {**os.environ, "PATH": str(tmp_path / "empty-bin")}
    result = subprocess.run([
        sys.executable, str(cli), "--input-format", "neutral", "--frontend", "verilator",
        "--source-revision", "abc123", "-s", "sample", "-d", str(tmp_path),
        "-c", str(config), "-t", str(tmp_path), "-o", str(reports),
    ], env=env, capture_output=True, text=True, timeout=30)
    assert result.returncode == 1, result.stdout + result.stderr
    labels = json.loads(report.read_text(encoding="utf-8"))["sample"]
    assert labels["main_hdl"] == "SpinalHDL"
    assert labels["generated_rtl"] is True
    assert labels["simulation_hdls"] == ["SystemVerilog"]
    assert labels["hdl_evidence"]["source_role"] == "authored_original"
    assert "language" not in labels
    assert labels["analysis"]["state"] == "partial"
    assert labels["simulation"]["state"] == "failed"
