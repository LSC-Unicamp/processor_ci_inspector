"""Scoped license selection and reference comparison with synthetic sources."""

import json

from scripts.compare_reference_csv import evaluate
from src import license_discovery
from src.hdl_discovery import discover_direct_hdl
from src.neutral_input import load_inspector_inputs


def _fixture(tmp_path, *, header=""):
    root = tmp_path / "checkout"
    (root / "rtl").mkdir(parents=True)
    (root / "rtl" / "cpu.sv").write_text(header + "\nmodule cpu; endmodule\n",
                                         encoding="utf-8")
    config = tmp_path / "sample.json"
    config.write_text(json.dumps({
        "kind": "core-config", "schema_version": "1.1.0",
        "config_key": "sample", "name": "Sample", "folder": "sample",
        "repository": "https://example.invalid/sample", "source_revision": "abc123",
        "source_sets": {"files": ["rtl/cpu.sv"]}, "elaboration": {"top": "cpu"},
    }), encoding="utf-8")
    inputs = load_inspector_inputs(config, source_root=root, source_revision="abc123",
                                   frontend="verilator", frontend_version="5.054", defaults={})
    return root, inputs, discover_direct_hdl(inputs, root)


def test_root_license_and_vendor_license_have_distinct_roles(tmp_path, monkeypatch):
    root, inputs, hdl = _fixture(tmp_path)
    (root / "LICENSE").write_text("root text")
    (root / "vendor").mkdir()
    (root / "vendor" / "COPYING").write_text("dependency text")
    monkeypatch.setattr(license_discovery, "_document_ids",
                        lambda path: ["Apache-2.0"] if path.name == "LICENSE" else ["MIT"])
    result = license_discovery.discover_licenses(root, inputs, hdl)
    assert result["main_license"] == "Apache-2.0"
    assert result["license_status"] == "inferred"
    assert result["other_licenses"] == ["MIT"]
    assert result["license_evidence"]["paths"] == ["LICENSE"]


def test_top_spdx_expression_overrides_root_document(tmp_path, monkeypatch):
    root, inputs, hdl = _fixture(tmp_path, header="// SPDX-License-Identifier: MIT OR Apache-2.0")
    (root / "LICENSE").write_text("root text")
    monkeypatch.setattr(license_discovery, "_document_ids", lambda _: ["BSD-3-Clause"])
    result = license_discovery.discover_licenses(root, inputs, hdl)
    assert result["main_license"] == "MIT OR Apache-2.0"
    assert result["license_status"] == "detected"
    assert result["other_licenses"] == ["BSD-3-Clause"]
    assert result["license_evidence"]["paths"] == ["rtl/cpu.sv"]


def test_framework_evidence_is_not_a_top_declaration_for_license_scoping(tmp_path, monkeypatch):
    root, inputs, _ = _fixture(tmp_path)
    generator = root / "rtl" / "Generator.scala"
    generator.write_text("// SPDX-License-Identifier: Apache-2.0\nclass Generator")
    (root / "LICENSE").write_text("root text")
    monkeypatch.setattr(license_discovery, "_document_ids", lambda _: ["MIT"])
    evidence = {
        "hdl_status": "detected",
        "hdl_evidence": {"method": "original_source_framework", "paths": ["rtl/Generator.scala"]},
    }
    result = license_discovery.discover_licenses(root, inputs, evidence)
    assert result["main_license"] == "MIT"
    assert result["license_evidence"]["scope"] == "repository"


def test_conflicting_root_texts_and_invalid_spdx_stay_ambiguous(tmp_path, monkeypatch):
    root, inputs, hdl = _fixture(tmp_path)
    (root / "LICENSE").write_text("one")
    (root / "COPYING").write_text("two")
    monkeypatch.setattr(license_discovery, "_document_ids",
                        lambda path: ["MIT"] if path.name == "LICENSE" else ["Apache-2.0"])
    result = license_discovery.discover_licenses(root, inputs, hdl)
    assert result["main_license"] is None
    assert result["license_status"] == "ambiguous"
    assert result["other_licenses"] == ["Apache-2.0", "MIT"]
    (root / "rtl" / "cpu.sv").write_text(
        "// SPDX-License-Identifier: Unknown-License\nmodule cpu; endmodule")
    assert license_discovery.discover_licenses(root, inputs, hdl)["license_status"] == "ambiguous"


def test_saved_license_matches_reviewed_csv(tmp_path, monkeypatch):
    root, inputs, hdl = _fixture(tmp_path)
    (root / "LICENSE").write_text("root text")
    monkeypatch.setattr(license_discovery, "_document_ids", lambda _: ["MIT"])
    result = license_discovery.discover_licenses(root, inputs, hdl)
    folder = tmp_path / "reports" / "sample"
    folder.mkdir(parents=True)
    (folder / "sample_labels.json").write_text(json.dumps({"sample": result}))
    reference = tmp_path / "expected.csv"
    reference.write_text("config,license\nsample,MIT\n")
    assert evaluate(reference, tmp_path / "reports")["summary"]["field_outcomes"] == {"match": 1}
