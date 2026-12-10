"""Bounded HDL 4A slice: serialized neutral static results and legacy consumers.

These focused fixtures save the four conventional/generated/ambiguous/missing
HDL statuses through the neutral compact-report writer, check source-role
separation and diagnostics in the saved JSON, repeat the serialization
byte-for-byte, preserve static labels through a fake-frontend compile failure
without stale label contamination, and exercise the legacy consumer projection
of the CSV evaluator. No real simulator is built and no pinned report is
rerun; see docs/hdl4a_serialization_checkpoint.md for the recorded limits.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

from scripts.compare_reference_csv import evaluate
from scripts.inspect_static import main as inspect_static
from src.language import identify_language
from src.neutral_input import load_inspector_inputs
from src.neutral_workflow import characterize_static

# The legacy writer module uses flat imports, so src/ must be importable
# (same pattern as tests/test_partial_labels.py and tests/test_cocotb_results.py).
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import main as legacy_main


def _neutral_fixture(base, tag, files, *, top="cpu", original=None, generator=False):
    """Write one minimal neutral core-config/v1 1.1.0 fixture and resolve it."""
    root = base / tag / "checkout"
    root.mkdir(parents=True)
    for path, contents in files.items():
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(contents, encoding="utf-8")
    sources = {"files": [path for path in files if path not in (original or [])]}
    if original is not None:
        sources["source_files"] = original
    document = {
        "kind": "core-config", "schema_version": "1.1.0",
        "config_key": "sample", "name": "Sample", "folder": "checkout",
        "repository": "https://example.invalid/sample", "source_revision": "abc123",
        "source_sets": sources, "elaboration": {"top": top},
    }
    if generator:
        document["preparation"] = {"generator": {}}
    config = base / tag / "sample.json"
    config.write_text(json.dumps(document), encoding="utf-8")
    inputs = load_inspector_inputs(
        config, source_root=root, source_revision="abc123", frontend="verilator",
        frontend_version="5.054", defaults={},
    )
    return inputs, root, config


def _static_argv(config, source_root, reports_dir):
    return ["--config", str(config), "--source-root", str(source_root),
            "--source-revision", "abc123", "--frontend", "verilator",
            "--frontend-version", "5.054", "--reports-dir", str(reports_dir)]


def _save_static(config, source_root, reports_dir):
    """Save one neutral static report and return the parsed saved document."""
    assert inspect_static(_static_argv(config, source_root, reports_dir)) == 0
    saved_path = reports_dir / "sample" / "sample_labels.json"
    return json.loads(saved_path.read_text(encoding="utf-8")), saved_path


def test_conventional_direct_top_saves_authored_role_and_separate_simulation_language(tmp_path):
    _, root, config = _neutral_fixture(tmp_path, "direct", {
        "original.v": "// SPDX-License-Identifier: Apache-2.0\nmodule cpu; endmodule\n",
        "driver.sv": "module driver; endmodule\n",
    }, original=["original.v"])
    saved, _ = _save_static(config, root, tmp_path / "reports")
    result = saved["sample"]
    assert result["main_hdl"] == "Verilog"
    assert result["hdl_status"] == "detected"
    assert result["generated_rtl"] is False
    assert result["simulation_hdls"] == ["SystemVerilog"]
    assert result["other_hdls"] == []
    evidence = result["hdl_evidence"]
    assert evidence["method"] == "top_declaration"
    assert evidence["source_role"] == "authored_original"
    assert evidence["paths"] == ["original.v"]
    assert evidence["top"] == "cpu"
    assert evidence["effective_job_digest"]
    # Source-role separation: the authored Verilog label is the original HDL;
    # the selected simulation RTL language stays in its own simulation role.
    assert "Verilog" not in result["simulation_hdls"]
    # The compact report also carries the static license section.
    assert result["main_license"] == "Apache-2.0"


def test_generated_spinalhdl_saves_authored_framework_with_selected_simulation_rtl(tmp_path):
    _, root, config = _neutral_fixture(tmp_path, "generated", {
        "Original.scala": ("// SPDX-License-Identifier: Apache-2.0\n"
                           "import spinal.core._\nclass Original extends Component\n"),
        "selected.sv": "module cpu; endmodule\n",
    }, original=["Original.scala"], generator=True)
    saved, _ = _save_static(config, root, tmp_path / "reports")
    result = saved["sample"]
    assert result["main_hdl"] == "SpinalHDL"
    assert result["hdl_status"] == "detected"
    assert result["generated_rtl"] is True
    assert result["simulation_hdls"] == ["SystemVerilog"]
    assert result["other_hdls"] == []
    evidence = result["hdl_evidence"]
    assert evidence["method"] == "original_source_framework"
    assert evidence["source_role"] == "authored_original"
    assert evidence["paths"] == ["Original.scala"]
    assert evidence["framework_candidates"] == {"SpinalHDL": ["Original.scala"]}
    # Source-role separation: the authored framework is the original label and
    # the selected simulation RTL language remains a separate simulation role;
    # the generated RTL never supplies the original HDL label.
    assert "SpinalHDL" not in result["simulation_hdls"]
    assert "SystemVerilog" not in result["other_hdls"]


def test_competing_frameworks_save_ambiguous_result_without_main_label(tmp_path):
    _, root, config = _neutral_fixture(tmp_path, "competing", {
        "one.scala": "import chisel3._\nclass One extends Module",
        "two.scala": "import spinal.core._\nclass Two extends Component",
        "cpu.sv": "module cpu; endmodule\n",
    }, original=["one.scala", "two.scala"])
    saved, _ = _save_static(config, root, tmp_path / "reports")
    result = saved["sample"]
    assert result["main_hdl"] is None
    assert result["hdl_status"] == "ambiguous"
    assert result["generated_rtl"] is None
    assert result["other_hdls"] == ["Scala (Chisel)", "SpinalHDL"]
    assert result["simulation_hdls"] == ["SystemVerilog"]
    evidence = result["hdl_evidence"]
    assert evidence["reason"] == "competing_original_hdl_evidence"
    assert evidence["paths"] == []
    assert evidence["framework_candidates"] == {
        "Scala (Chisel)": ["one.scala"], "SpinalHDL": ["two.scala"],
    }


def test_missing_original_source_saves_unresolved_with_source_error(tmp_path):
    _, root, config = _neutral_fixture(tmp_path, "missing", {
        "cpu.sv": "module cpu; endmodule\n",
    }, original=["build.scala"], generator=True)
    saved, _ = _save_static(config, root, tmp_path / "reports")
    result = saved["sample"]
    assert result["main_hdl"] is None
    assert result["hdl_status"] == "unresolved"
    assert result["generated_rtl"] is True
    assert result["simulation_hdls"] == ["SystemVerilog"]
    evidence = result["hdl_evidence"]
    assert evidence["original_source_errors"] == {"build.scala": "source_missing"}
    assert evidence["original_source_error_count"] == 1
    assert evidence["reason"] == "original_source_analysis_incomplete"
    assert evidence["paths"] == []
    # The missing authored source never becomes the simulation RTL label.
    assert result["other_hdls"] == []


def test_saved_static_results_repeat_byte_for_byte(tmp_path):
    files = {"original.v": "// SPDX-License-Identifier: Apache-2.0\nmodule cpu; endmodule\n",
             "driver.sv": "module driver; endmodule\n"}
    inputs, root, config = _neutral_fixture(tmp_path / "tree_a", "direct", files,
                                            original=["original.v"])
    first = characterize_static(root, inputs)
    second = characterize_static(root, inputs)
    assert json.dumps(second, sort_keys=True) == json.dumps(first, sort_keys=True)

    # Identical documents at separate paths serialize to identical bytes.
    _, other_root, other_config = _neutral_fixture(tmp_path / "tree_b", "direct", files,
                                                   original=["original.v"])
    assert inspect_static(_static_argv(config, root, tmp_path / "reports_a")) == 0
    assert inspect_static(_static_argv(other_config, other_root, tmp_path / "reports_b")) == 0
    saved_a = (tmp_path / "reports_a" / "sample" / "sample_labels.json").read_bytes()
    saved_b = (tmp_path / "reports_b" / "sample" / "sample_labels.json").read_bytes()
    assert saved_a == saved_b
    assert saved_a.endswith(b"\n")
    assert json.loads(saved_a)["sample"]["main_hdl"] == "Verilog"


def _failing_neutral_run(tmp_path):
    """Minimal neutral CLI run whose fake frontend fails at the -cc compile step."""
    source = tmp_path / "prepared" / "checkout"
    source.mkdir(parents=True)
    (source / "core.sv").write_text(
        "// SPDX-License-Identifier: Apache-2.0\nmodule cpu; endmodule\n",
        encoding="utf-8",
    )
    document = {
        "kind": "core-config", "schema_version": "1.1.0",
        "config_key": "sample", "name": "Sample", "folder": "checkout",
        "repository": "https://example.invalid/sample", "source_revision": "abc123",
        "source_sets": {"files": ["core.sv"]},
        "elaboration": {"top": "cpu"},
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
        "  -cc) exit 7;;\n"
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
    env = {**os.environ,
           "PATH": f"{binaries}:{Path(sys.executable).parent}:{os.environ['PATH']}"}
    report = output / "sample" / "sample_labels.json"
    return args, env, report


def test_neutral_cli_compile_failure_preserves_static_serialization_and_replaces_stale_labels(
    tmp_path,
):
    args, env, report = _failing_neutral_run(tmp_path)
    report.parent.mkdir(parents=True)
    report.write_text(json.dumps({"sample": {
        "main_hdl": "VHDL", "hdl_status": "detected", "language": "Verilog",
        "generated_rtl": True, "hdl_evidence": {"paths": ["stale.v"]},
        "main_license": "MIT", "bits": 64,
    }}), encoding="utf-8")

    result = subprocess.run(args, env=env, capture_output=True, text=True, timeout=60)
    assert result.returncode == 1, result.stdout + result.stderr
    labels = json.loads(report.read_text(encoding="utf-8"))["sample"]
    # The current static characterization replaced every stale serialized
    # field; no prior label content survives in the saved report.
    assert labels["main_hdl"] == "SystemVerilog"
    assert labels["hdl_status"] == "detected"
    assert labels["generated_rtl"] is False
    assert labels["simulation_hdls"] == ["SystemVerilog"]
    assert labels["hdl_evidence"]["paths"] == ["core.sv"]
    assert labels["main_license"] == "Apache-2.0"
    # The neutral report has no legacy 'language' projection (recorded gap in
    # docs/hdl4a_serialization_checkpoint.md), so the stale key is gone.
    assert "language" not in labels
    assert "bits" not in labels
    # The static result survived the failed compile with explicit diagnostics.
    assert labels["analysis"]["state"] == "partial"
    assert labels["simulation"]["state"] == "failed"
    assert labels["simulation"]["frontend_version"] == "Verilator 5.054 test fixture"
    assert any(call["argv"][1] == "-cc"
               for call in labels["simulation"]["frontend_invocations"])


def test_legacy_language_report_projects_through_csv_evaluator(tmp_path):
    # The legacy language producer is identify_language over the flat config;
    # generate_labels_file is the pure legacy writer (no production edits).
    core = tmp_path / "legacy_core"
    core.mkdir()
    (core / "cpu.sv").write_text("module cpu; endmodule\n", encoding="utf-8")
    language = identify_language(str(core), {"files": ["cpu.sv"], "top_module": "cpu"})
    assert language == "SystemVerilog"

    output = tmp_path / "legacy_reports"
    legacy_main.generate_labels_file("sample", ["MIT"], 32, False, language,
                                     str(output))
    saved = json.loads((output / "sample" / "sample_labels.json")
                       .read_text(encoding="utf-8"))["sample"]
    assert saved["language"] == "SystemVerilog"
    # The legacy report shape carries no main_hdl / hdl_status key.
    assert "main_hdl" not in saved
    assert "hdl_status" not in saved

    # End to end: the legacy writer's own output is consumed by the CSV
    # evaluator through the language fallback.
    expected = tmp_path / "expected.csv"
    expected.write_text("config,hdl\nsample,SystemVerilog\n", encoding="utf-8")
    comparison = evaluate(expected, output)
    field = comparison["results"][0]["fields"]["hdl"]
    assert field["status"] == "match"
    assert field["report_path"] == "language"
    assert field["actual"] == "SystemVerilog"


def test_csv_evaluator_prefers_main_hdl_and_never_falls_back_over_explicit_null(tmp_path):
    reports = tmp_path / "reports"
    (reports / "legacy_only").mkdir(parents=True)
    (reports / "legacy_only" / "legacy_only_labels.json").write_text(
        json.dumps({"legacy_only": {"language": "Verilog"}}), encoding="utf-8")
    (reports / "both_present").mkdir(parents=True)
    (reports / "both_present" / "both_present_labels.json").write_text(
        json.dumps({"both_present": {"main_hdl": "SystemVerilog",
                                     "language": "Verilog"}}), encoding="utf-8")
    (reports / "null_main").mkdir(parents=True)
    (reports / "null_main" / "null_main_labels.json").write_text(
        json.dumps({"null_main": {"main_hdl": None, "language": "Verilog"}}),
        encoding="utf-8")
    expected = tmp_path / "expected.csv"
    expected.write_text(
        "config,hdl\nlegacy_only,Verilog\nboth_present,SystemVerilog\n"
        "null_main,Verilog\n", encoding="utf-8")

    comparison = evaluate(expected, reports)
    fields = {item["config"]: item["fields"]["hdl"] for item in comparison["results"]}
    # main_hdl-first: both keys present selects main_hdl.
    assert fields["both_present"]["status"] == "match"
    assert fields["both_present"]["report_path"] == "main_hdl"
    # Absent main_hdl falls back to language.
    assert fields["legacy_only"]["status"] == "match"
    assert fields["legacy_only"]["report_path"] == "language"
    # An explicitly null main_hdl is a present value: unavailable, not a
    # fallback to language.
    assert fields["null_main"]["status"] == "unavailable"
    # Only the hdl column is compared, so field outcomes are exactly:
    assert comparison["summary"]["field_outcomes"] == {
        "match": 2, "unavailable": 1}
