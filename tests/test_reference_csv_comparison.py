"""Focused checks for the read-only 202-config Inspector reference evaluator."""

import csv
import json
from pathlib import Path

import pytest

from scripts.compare_reference_csv import evaluate, load_references, main


def _write_csv(path: Path, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["config", "license", "hdl", "xlen",
                                                    "datapath_organization", "superscalar",
                                                    "forwarding_present"])
        writer.writeheader()
        writer.writerows(rows)


def _write_labels(root: Path, name: str, labels):
    folder = root / name
    folder.mkdir(parents=True)
    (folder / f"{name}_labels.json").write_text(json.dumps({name: labels}), encoding="utf-8")


def test_matches_reviewed_fields_and_preserves_unreviewed_or_missing(tmp_path):
    expected = tmp_path / "expected.csv"
    _write_csv(expected, [
        {"config": "core_a", "license": "Apache-2.0", "hdl": "Scala (Chisel)",
         "xlen": "32", "datapath_organization": "pipelined", "superscalar": "false",
         "forwarding_present": ""},
        {"config": "core_b", "license": "N/A", "hdl": "VHDL", "xlen": "64",
         "datapath_organization": "multicycle", "superscalar": "true",
         "forwarding_present": "true"},
    ])
    reports = tmp_path / "reports"
    _write_labels(reports, "core_a", {"main_license": "Apache-2.0", "main_hdl": "Chisel",
                                      "bits": 32, "datapath": {"type": "pipelined"},
                                      "superscalar": False})
    _write_labels(reports, "core_b", {"main_hdl": "VHDL", "bits": 32,
                                      "pipeline": False, "multicycle": True,
                                      "superscalar": "Undetected"})
    result = evaluate(expected, reports)
    by_name = {row["config"]: row for row in result["results"]}
    assert by_name["core_a"]["status"] == "matched"
    assert by_name["core_a"]["fields"]["forwarding_present"]["status"] == "unreviewed"
    assert by_name["core_b"]["status"] == "discrepancy"
    assert by_name["core_b"]["fields"]["license"]["status"] == "not_applicable"
    assert by_name["core_b"]["fields"]["xlen"]["status"] == "discrepancy"
    assert by_name["core_b"]["fields"]["superscalar"]["status"] == "unavailable"
    assert by_name["core_b"]["fields"]["forwarding_present"]["status"] == "unavailable"
    assert result["summary"]["field_outcomes"]["discrepancy"] == 1
    assert result["summary"]["config_outcomes"]["discrepancy"] == 1


def test_missing_report_and_wrong_core_are_separate_outcomes(tmp_path):
    expected = tmp_path / "expected.csv"
    _write_csv(expected, [{"config": "missing", "hdl": "Verilog"},
                          {"config": "wrong", "hdl": "Verilog"}])
    reports = tmp_path / "reports"
    _write_labels(reports, "wrong", {"language": "Verilog"})
    (reports / "wrong" / "wrong_labels.json").write_text(
        json.dumps({"another_core": {"language": "Verilog"}}), encoding="utf-8"
    )
    result = evaluate(expected, reports)
    assert [row["status"] for row in result["results"]] == ["missing_report", "invalid_report"]
    assert result["summary"]["reports_found"] == 0


def test_new_reference_field_can_map_to_new_report_path(tmp_path):
    expected = tmp_path / "expected.csv"
    expected.write_text("config,custom_property\ncore_a,banked\n", encoding="utf-8")
    mapping = tmp_path / "field-map.json"
    mapping.write_text(json.dumps({"custom_property": {"paths": ["gpr.layout"],
                                                        "kind": "text"}}), encoding="utf-8")
    reports = tmp_path / "reports"
    _write_labels(reports, "core_a", {"gpr": {"layout": "banked"}})
    assert evaluate(expected, reports, field_map=mapping)["results"][0]["status"] == "matched"


def test_checked_in_reference_covers_unique_202_configurations():
    source = Path(__file__).resolve().parents[1] / "references" / "expected_filters.csv"
    columns, rows = load_references(source)
    assert len(rows) == 202
    assert len({row["config"] for row in rows}) == 202
    assert {"gpr_layout", "regfile_write_topology", "forwarding_types", "isa_claim"} <= set(columns)
    assert all(not row["forwarding_types"] for row in rows)


def test_duplicate_configuration_is_rejected(tmp_path):
    expected = tmp_path / "expected.csv"
    expected.write_text("config,hdl\ncore_a,Verilog\ncore_a,VHDL\n", encoding="utf-8")
    with pytest.raises(ValueError, match="unique"):
        load_references(expected)


def test_cli_writes_json_and_strict_gate_rejects_missing_reviewed_value(tmp_path):
    expected = tmp_path / "expected.csv"
    expected.write_text("config,hdl,xlen\ncore_a,Verilog,32\n", encoding="utf-8")
    reports = tmp_path / "reports"
    _write_labels(reports, "core_a", {"main_hdl": "Verilog"})
    output = tmp_path / "comparison.json"
    argv = ["--expected-csv", str(expected), "--reports-dir", str(reports),
            "--json-report", str(output)]
    assert main(argv) == 0
    assert main(argv + ["--fail-on-discrepancy"]) == 1
    saved = json.loads(output.read_text(encoding="utf-8"))
    assert saved["summary"]["config_outcomes"] == {"partial": 1}
    assert saved["results"][0]["fields"]["xlen"]["status"] == "unavailable"
