"""Direct RTL language evidence and CSV comparison without a simulator."""

import json

import pytest

from scripts.compare_reference_csv import evaluate
from scripts.inspect_static_hdl import main as inspect_static_hdl
from src.hdl_discovery import discover_direct_hdl
from src.neutral_input import load_inspector_inputs


def _inputs(tmp_path, files, *, top="cpu", original=None, overrides=None):
    root = tmp_path / "checkout"
    root.mkdir(parents=True)
    for path, contents in files.items():
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(contents, encoding="utf-8")
    sources = {"files": list(files)}
    if original is not None:
        sources["source_files"] = original
    if overrides:
        sources["language_overrides"] = overrides
    doc = {"kind": "core-config", "schema_version": "1.1.0",
           "config_key": "sample", "name": "Sample", "folder": "sample",
           "repository": "https://example.invalid/sample", "source_revision": "abc123",
           "source_sets": sources, "elaboration": {"top": top}}
    config = tmp_path / "sample.json"
    config.write_text(json.dumps(doc), encoding="utf-8")
    inputs = load_inspector_inputs(
        config, source_root=root, source_revision="abc123", frontend="verilator",
        frontend_version="5.054", defaults={},
    )
    return inputs, root


def test_top_declaration_beats_larger_dependency_and_comment_decoys(tmp_path):
    inputs, root = _inputs(tmp_path, {
        "deps.v": "// module cpu;\nmodule helper;\n" + "wire x;\n" * 200,
        "top.sv": '/* module cpu; */\nmodule cpu #(parameter WIDTH=32) ();\n'
                  '  string s = "module cpu";\nendmodule\n',
    })
    result = discover_direct_hdl(inputs, root)
    assert result["main_hdl"] == "SystemVerilog"
    assert result["hdl_status"] == "detected"
    assert result["simulation_hdls"] == ["Verilog", "SystemVerilog"]
    assert result["hdl_evidence"]["paths"] == ["top.sv"]


def test_vhdl_entity_case_and_language_override(tmp_path):
    inputs, root = _inputs(tmp_path, {"cpu.vhd": "-- entity cpu is\nentity CPU is\nend;"})
    assert discover_direct_hdl(inputs, root)["main_hdl"] == "VHDL"
    inputs2, root2 = _inputs(tmp_path / "second", {"cpu.v": "module cpu; endmodule"},
                              overrides={"cpu.v": "systemverilog"})
    assert discover_direct_hdl(inputs2, root2)["main_hdl"] == "SystemVerilog"


def test_ambiguous_or_missing_top_remains_unresolved(tmp_path):
    inputs, root = _inputs(tmp_path, {"a.sv": "module cpu; endmodule",
                                      "b.sv": "module cpu; endmodule"})
    result = discover_direct_hdl(inputs, root)
    assert result["main_hdl"] is None
    assert result["hdl_evidence"]["reason"] == "top_ambiguous"
    inputs2, root2 = _inputs(tmp_path / "other", {"a.sv": "module helper; endmodule"})
    assert discover_direct_hdl(inputs2, root2)["hdl_evidence"]["reason"] == "top_absent"


def test_authored_generator_sources_do_not_become_generated_rtl_language(tmp_path):
    inputs, root = _inputs(tmp_path, {"cpu.sv": "module cpu; endmodule"},
                           original=["build.scala"])
    result = discover_direct_hdl(inputs, root)
    assert result["main_hdl"] is None
    assert result["hdl_evidence"]["reason"] == "authored_source_framework_analysis_pending"


def test_saved_direct_result_can_be_checked_by_reference_csv(tmp_path):
    inputs, root = _inputs(tmp_path, {"cpu.sv": "module cpu; endmodule"})
    result = discover_direct_hdl(inputs, root)
    reports = tmp_path / "reports" / "sample"
    reports.mkdir(parents=True)
    (reports / "sample_labels.json").write_text(json.dumps({"sample": result}),
                                                  encoding="utf-8")
    reference = tmp_path / "expected.csv"
    reference.write_text("config,hdl\nsample,SystemVerilog\n", encoding="utf-8")
    comparison = evaluate(reference, tmp_path / "reports")
    assert comparison["summary"]["field_outcomes"] == {"match": 1}


def test_static_report_cli_saves_without_overwriting_prior_evidence(tmp_path):
    _, root = _inputs(tmp_path, {"cpu.sv": "module cpu; endmodule"})
    argv = ["--config", str(tmp_path / "sample.json"), "--source-root", str(root),
            "--source-revision", "abc123", "--frontend", "verilator",
            "--frontend-version", "5.054", "--reports-dir", str(tmp_path / "reports")]
    assert inspect_static_hdl(argv) == 0
    saved = tmp_path / "reports" / "sample" / "sample_labels.json"
    assert json.loads(saved.read_text(encoding="utf-8"))["sample"]["main_hdl"] == "SystemVerilog"
    with pytest.raises(FileExistsError):
        inspect_static_hdl(argv)
