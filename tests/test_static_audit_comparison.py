"""Review pins and refusal behavior for the 202-key static comparison."""

import hashlib
import json
from pathlib import Path

import scripts.compare_static_audit as comparison
from scripts.compare_static_audit import (
    authored_top,
    classify_hdl,
    classify_license,
    collect_one,
    hdl_audit_value,
    load_audit,
)


ROOT = Path(__file__).resolve().parents[1]


def test_reviewed_audits_keep_corrections_and_confirmed_rows_distinct():
    license_rows = load_audit(ROOT / "golden_cases/license_audit_reviewed.csv", "csv_license")
    hdl_rows = load_audit(ROOT / "golden_cases/hdl_audit_reviewed.csv", "csv_hdl")
    assert set(license_rows) == set(hdl_rows)
    corrected = [row for row in license_rows.values()
                 if row["reference_status"] == "source_reviewed_correction"]
    assert len(corrected) == 26
    assert all(row["csv_license"] != row["original_csv_license"] and row["review_source"]
               for row in corrected)
    assert sum(row["reference_status"] == "unresolved_main"
               for row in license_rows.values()) == 17
    assert sum(row["reference_status"] == "confirmed"
               for row in hdl_rows.values()) == 25
    assert sum(row["reference_status"] == "uncertain"
               for row in hdl_rows.values()) == 0


def test_null_license_main_is_not_promoted_into_a_reference_match():
    corrected = {"csv_license": "GPL-2.0-or-later",
                 "reference_status": "source_reviewed_correction"}
    unresolved = {"csv_license": "GPL-3.0", "reference_status": "unresolved_main"}
    no_license = {"csv_license": "N/A", "reference_status": "no_license_identified"}
    assert classify_license(None, corrected) == "unresolved"
    assert classify_license(None, unresolved) == "unresolved"
    assert classify_license(None, no_license) == "match"
    assert classify_license("MIT", no_license) == "unexpected_selection"
    assert classify_hdl(None, {"csv_hdl": "Verilog", "reference_status": "uncertain"}) == "unresolved"


def test_audit_uses_source_set_dialect_only_for_detected_direct_rtl():
    hdl = {"main_hdl": "Verilog", "hdl_status": "detected",
           "source_set_compile_dialect": "SystemVerilog"}
    assert hdl_audit_value(hdl, generated=False) == (
        "SystemVerilog", "source_set_compile_dialect")
    assert hdl_audit_value(hdl, generated=True) == ("Verilog", "main_hdl")
    hdl["source_set_compile_dialect"] = None
    assert hdl_audit_value(hdl, generated=False) == (None, "source_set_compile_dialect")


def test_authored_top_keeps_generated_simulation_top_for_license(tmp_path, monkeypatch):
    source = tmp_path / "cores" / "example"
    source.mkdir(parents=True)
    (source / "authored.sv").write_text("module cpu; endmodule\n")
    (source / "sim.sv").write_text("module simtop; endmodule\n")
    config = {"folder": "example", "top_module": "simtop",
              "source_top_module": "cpu", "source_files": ["authored.sv"],
              "files": ["sim.sv"], "pre_script": "prepare"}
    path = tmp_path / "config" / "cores" / "example.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(config))
    ref = {"source_folder": "example",
           "config_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
           "source_head": "a" * 40}
    seen = []

    def license_probe(_source, _inputs, hdl, *, fallback_sources):
        seen.append((hdl["hdl_evidence"]["top"], fallback_sources["source_files"]))
        return {"main_license": None, "license_status": "undetected",
                "license_evidence": {"method": "none", "scan_complete": True, "paths": []}}

    monkeypatch.setattr(comparison, "discover_licenses", license_probe)
    result = collect_one(
        "example", tmp_path,
        {**ref, "csv_license": "N/A", "original_csv_license": "N/A",
         "assessment": "no_license_identified", "reference_status": "no_license_identified"},
        {**ref, "csv_hdl": "SystemVerilog", "reference_status": "confirmed"},
        {source.resolve(): ("a" * 40, False)},
    )
    assert result["hdl_comparison"] == result["license_comparison"] == "match"
    assert result["main_hdl"] == "SystemVerilog"
    assert result["source_top_module"] == "cpu"
    assert result["simulation_top_module"] == "simtop"
    assert seen == [("simtop", ["authored.sv"])]
    assert authored_top({"top_module": "cpu"}) == "cpu"


def test_changed_config_bytes_refuse_comparison_before_discovery(tmp_path):
    license_rows = load_audit(ROOT / "golden_cases/license_audit_reviewed.csv", "csv_license")
    hdl_rows = load_audit(ROOT / "golden_cases/hdl_audit_reviewed.csv", "csv_hdl")
    source = tmp_path / "cores" / "ibex"
    source.mkdir(parents=True)
    config_dir = tmp_path / "config" / "cores"
    config_dir.mkdir(parents=True)
    (config_dir / "ibex.json").write_text(json.dumps({"folder": "ibex"}))
    result = collect_one(
        "ibex", tmp_path, license_rows["ibex"], hdl_rows["ibex"],
        {source: (license_rows["ibex"]["source_head"], False)},
    )
    assert result["hdl_comparison"] == result["license_comparison"] == "error"
    assert "differ from audit pins" in result["error"]
