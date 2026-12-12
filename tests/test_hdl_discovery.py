"""Direct RTL language evidence and CSV comparison without a simulator."""

import json
import subprocess

import pytest

from scripts.compare_reference_csv import evaluate
from scripts.inspect_static import main as inspect_static
from src.hdl_discovery import discover_direct_hdl
from src.static.hdl.language import identify_language
from src.neutral_input import load_inspector_inputs


def _inputs(tmp_path, files, *, top="cpu", original=None, overrides=None, generator=False):
    root = tmp_path / "checkout"
    root.mkdir(parents=True)
    for path, contents in files.items():
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(contents, encoding="utf-8")
    sources = {"files": [path for path in files if path not in (original or [])]}
    if original is not None:
        sources["source_files"] = original
    if overrides:
        sources["language_overrides"] = overrides
    doc = {"kind": "core-config", "schema_version": "1.1.0",
           "config_key": "sample", "name": "Sample", "folder": "sample",
           "repository": "https://example.invalid/sample", "source_revision": "abc123",
           "source_sets": sources, "elaboration": {"top": top}}
    if generator:
        doc["preparation"] = {"generator": {}}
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
    assert result["other_hdls"] == ["Verilog"]


def test_systemverilog_headers_do_not_block_selected_top(tmp_path):
    inputs, root = _inputs(tmp_path, {
        "defs.svh": "`define WIDTH 32\n// module cpu;\n",
        "top.sv": "// SPDX-License-Identifier: Apache-2.0 WITH SHL-2.1\n"
                  "module cpu; endmodule\n",
    })
    result = discover_direct_hdl(inputs, root)
    assert result["main_hdl"] == "SystemVerilog"
    assert result["hdl_status"] == "detected"
    assert result["hdl_evidence"]["paths"] == ["top.sv"]


def test_non_compilation_headers_do_not_block_selected_top(tmp_path):
    inputs, root = _inputs(tmp_path, {
        "defs.h": "`define WIDTH 32\n",
        "regs.vh": "`define REG_COUNT 8\n",
        "top.v": "module cpu; endmodule\n",
    })
    result = discover_direct_hdl(inputs, root)
    assert result["main_hdl"] == "Verilog"
    assert result["hdl_evidence"]["paths"] == ["top.v"]
    assert result["simulation_hdls"] == ["Verilog"]
    inputs_with_unknown, unknown_root = _inputs(tmp_path / "unknown", {
        "unexpected.txt": "module cpu; endmodule\n",
        "top.v": "module cpu; endmodule\n",
    })
    assert discover_direct_hdl(inputs_with_unknown, unknown_root)[
        "hdl_evidence"]["reason"] == "unsupported_simulation_source_language"


def test_damaged_comment_bytes_do_not_hide_top_but_code_bytes_still_fail(tmp_path):
    inputs, root = _inputs(tmp_path, {
        "helper.v": "module helper; endmodule\n",
        "top.v": "module cpu; endmodule\n",
    })
    (root / "helper.v").write_bytes(b"// damaged \xff\n/* also \xfe */\nmodule helper; endmodule\n")
    assert discover_direct_hdl(inputs, root)["main_hdl"] == "Verilog"
    (root / "helper.v").write_bytes(b"module helper; wire \xff; endmodule\n")
    result = discover_direct_hdl(inputs, root)
    assert result["main_hdl"] is None
    assert result["hdl_evidence"]["reason"] == "source_unreadable"


def test_multiline_parameterized_top_with_instantiation_decoys(tmp_path):
    inputs, root = _inputs(tmp_path, {
        "wrap.v": "module wrapper;\n  cpu #(.WIDTH(8)) u_cpu (.clk(clk));\nendmodule\n",
        "top.sv": "module cpu #(\n    parameter WIDTH = 32,\n    parameter DEPTH = 16\n) (\n"
                  "    input wire clk\n);\n  wire [WIDTH-1:0] reg_file;\nendmodule\n",
    })
    result = discover_direct_hdl(inputs, root)
    assert result["main_hdl"] == "SystemVerilog"
    assert result["hdl_status"] == "detected"
    assert result["generated_rtl"] is False
    assert result["hdl_evidence"]["paths"] == ["top.sv"]


def test_direct_top_is_stable_across_dependency_size_count_and_order(tmp_path):
    files = {"top.sv": "module cpu; endmodule\n",
             **{f"deps/{index}.v": "module helper; endmodule\n" * (index + 1)
                for index in range(5)}}
    first, root = _inputs(tmp_path, files)
    baseline = discover_direct_hdl(first, root)
    assert baseline["main_hdl"] == "SystemVerilog"
    assert baseline["other_hdls"] == ["Verilog"]
    for index in range(5):
        (root / f"deps/{index}.v").write_text("wire x;\n" * 1000, encoding="utf-8")
    second, other_root = _inputs(tmp_path / "reordered", dict(reversed(list(files.items()))))
    assert discover_direct_hdl(first, root)["main_hdl"] == baseline["main_hdl"]
    assert discover_direct_hdl(second, other_root)["main_hdl"] == baseline["main_hdl"]


def test_top_file_language_and_source_set_compile_dialect_are_separate(tmp_path):
    inputs, root = _inputs(tmp_path, {
        "top.v": "module cpu; endmodule\n",
        "dependency.v": "module helper; always_comb begin end endmodule\n",
    })
    result = discover_direct_hdl(inputs, root)
    assert result["main_hdl"] == "SystemVerilog"
    assert result["top_file_language"] == "Verilog"
    assert result["top_file_compile_dialect"] == "Verilog"
    assert result["source_set_compile_dialect"] == "SystemVerilog"
    assert result["source_set_dialect_evidence"]["path"] == "dependency.v"
    assert result["source_set_dialect_evidence"]["feature"] == "always"
    assert result["source_set_dialect_evidence"]["preprocessor_evaluated"] is False
    assert identify_language(str(root), {
        "top_module": "cpu", "files": ["top.v", "dependency.v"]}) == "SystemVerilog"

    (root / "dependency.v").write_text("module helper; endmodule\n")
    (root / "top.v").write_text("module cpu(input logic clk); endmodule\n")
    changed = discover_direct_hdl(inputs, root)
    assert changed["main_hdl"] == "SystemVerilog"
    assert changed["top_file_language"] == "Verilog"
    assert changed["top_file_compile_dialect"] == "SystemVerilog"
    assert changed["source_set_compile_dialect"] == "SystemVerilog"
    assert changed["source_set_dialect_evidence"]["path"] == "top.v"
    assert changed["source_set_dialect_evidence"]["line"] == 1


def test_dialect_scan_ignores_comment_and_string_decoys(tmp_path):
    inputs, root = _inputs(tmp_path, {
        "top.v": 'module cpu; // always_comb\n'
                 'initial $display("logic always_ff package"); endmodule\n',
        "header.vh": "`define ENABLE 1\n",
    })
    result = discover_direct_hdl(inputs, root)
    assert result["main_hdl"] == result["source_set_compile_dialect"] == "Verilog"
    assert result["source_set_dialect_evidence"]["source_count"] == 2


def test_incompatible_direct_source_dialects_do_not_promote_top(tmp_path):
    inputs, root = _inputs(tmp_path, {
        "top.v": "module cpu; endmodule\n",
        "helper.vhd": "entity helper is end entity;\n",
    })
    result = discover_direct_hdl(inputs, root)
    assert result["top_file_language"] == "Verilog"
    assert result["source_set_compile_dialect"] is None
    assert result["main_hdl"] is None
    assert result["hdl_status"] == "unresolved"
    assert result["hdl_evidence"]["reason"] == "source_set_dialect_unresolved"
    assert result["source_set_dialect_evidence"]["reason"] == "incompatible_source_dialects"


def test_vhdl_entity_case_and_language_override(tmp_path):
    inputs, root = _inputs(tmp_path, {"cpu.vhd": "-- entity cpu is\nentity CPU is\nend;"})
    assert discover_direct_hdl(inputs, root)["main_hdl"] == "VHDL"
    assert discover_direct_hdl(inputs, root)["source_set_compile_dialect"] == "VHDL"
    inputs2, root2 = _inputs(tmp_path / "second", {"cpu.v": "module cpu; endmodule"},
                              overrides={"cpu.v": "systemverilog"})
    assert discover_direct_hdl(inputs2, root2)["main_hdl"] == "SystemVerilog"


def test_vhdl_wrapper_instantiation_does_not_replace_core_entity(tmp_path):
    wrapper = ("library ieee;\nuse ieee.std_logic_1164.all;\n\n"
               "entity processorci_top is\nend entity;\n\n"
               "architecture rtl of processorci_top is\n"
               "  component cpu is\n  end component;\n"
               + "".join(f"  signal pad_{index} : std_logic;\n" for index in range(50))
               + "begin\n  u_cpu : component cpu;\nend architecture;\n")
    inputs, root = _inputs(tmp_path, {"wrapper.vhd": wrapper,
                                      "core.vhd": "entity cpu is\nend entity;\n"})
    result = discover_direct_hdl(inputs, root)
    assert result["main_hdl"] == "VHDL"
    assert result["hdl_status"] == "detected"
    assert result["generated_rtl"] is False
    assert result["hdl_evidence"]["paths"] == ["core.vhd"]


def test_ambiguous_or_missing_top_remains_unresolved(tmp_path):
    inputs, root = _inputs(tmp_path, {"a.sv": "module cpu; endmodule",
                                      "b.sv": "module cpu; endmodule"})
    result = discover_direct_hdl(inputs, root)
    assert result["main_hdl"] is None
    assert result["hdl_evidence"]["reason"] == "top_ambiguous"
    inputs2, root2 = _inputs(tmp_path / "other", {"a.sv": "module helper; endmodule"})
    assert discover_direct_hdl(inputs2, root2)["hdl_evidence"]["reason"] == "top_absent"


def test_missing_authored_sources_do_not_become_generated_rtl_language(tmp_path):
    inputs, root = _inputs(tmp_path, {"cpu.sv": "module cpu; endmodule"},
                           original=["build.scala"], generator=True)
    result = discover_direct_hdl(inputs, root)
    assert result["main_hdl"] is None
    assert result["generated_rtl"] is True
    assert result["simulation_hdls"] == ["SystemVerilog"]
    assert result["hdl_evidence"]["original_source_errors"] == {"build.scala": "source_missing"}


def test_original_framework_does_not_require_generated_top_name_or_order(tmp_path):
    files = {
        "Original.scala": "import chisel3._\nclass Original extends Module",
        "Helper.scala": "package helper\nclass Helper",
        "generated.v": "module cpu; endmodule",
    }
    inputs, root = _inputs(tmp_path, files, original=["Helper.scala", "Original.scala", "Original.scala"])
    result = discover_direct_hdl(inputs, root)
    assert result["main_hdl"] == "Scala (Chisel)"
    assert result["source_set_compile_dialect"] is None
    assert result["generated_rtl"] is True
    assert result["simulation_hdls"] == ["Verilog"]
    assert result["other_hdls"] == []
    assert result["hdl_evidence"]["paths"] == ["Original.scala"]
    assert result["hdl_evidence"]["source_role"] == "authored_original"

    reordered, other_root = _inputs(tmp_path / "other", files, original=["Original.scala", "Helper.scala"])
    assert discover_direct_hdl(reordered, other_root) == result


def test_generated_simulation_keeps_uniquely_declared_authored_rtl_top(tmp_path):
    files = {
        "authored/top.sv": "// SPDX-License-Identifier: MIT\nmodule cpu; endmodule\n",
        "authored/helper.sv": "module helper; endmodule\n",
        "generated/wrap.sv": "module generated_wrap; endmodule\n",
    }
    inputs, root = _inputs(tmp_path, files,
                           original=["authored/top.sv", "authored/helper.sv"],
                           generator=True)
    result = discover_direct_hdl(inputs, root)
    assert result["main_hdl"] == "SystemVerilog"
    assert result["hdl_status"] == "detected"
    assert result["generated_rtl"] is True
    assert result["hdl_evidence"]["paths"] == ["authored/top.sv"]
    assert result["hdl_evidence"]["source_role"] == "authored_original"

    (root / "authored/helper.sv").write_text("module cpu; endmodule\n", encoding="utf-8")
    ambiguous = discover_direct_hdl(inputs, root)
    assert ambiguous["hdl_status"] == "unresolved"
    assert ambiguous["hdl_evidence"]["reason"] == "top_ambiguous"


def test_competing_frameworks_remain_ambiguous(tmp_path):
    inputs, root = _inputs(tmp_path, {
        "one.scala": "import chisel3._\nclass One extends Module",
        "two.scala": "import spinal.core._\nclass Two extends Component",
        "cpu.sv": "module cpu; endmodule",
    }, original=["one.scala", "two.scala"])
    result = discover_direct_hdl(inputs, root)
    assert result["main_hdl"] is None
    assert result["hdl_status"] == "ambiguous"
    assert result["hdl_evidence"]["framework_candidates"] == {
        "Scala (Chisel)": ["one.scala"], "SpinalHDL": ["two.scala"],
    }
    assert result["simulation_hdls"] == ["SystemVerilog"]
    assert result["other_hdls"] == ["Scala (Chisel)", "SpinalHDL"]


def test_mixed_original_rtl_and_framework_is_ambiguous_with_separate_roles(tmp_path):
    inputs, root = _inputs(tmp_path, {
        "cpu.v": "module cpu; endmodule",
        "build.scala": "import chisel3._\nclass CPU extends Module",
        "sim.sv": "module helper; endmodule",
    }, original=["cpu.v", "build.scala"])
    result = discover_direct_hdl(inputs, root)
    assert result["hdl_status"] == "ambiguous"
    assert result["hdl_evidence"]["reason"] == "competing_original_hdl_evidence"
    assert result["other_hdls"] == ["Verilog", "Scala (Chisel)"]
    assert result["simulation_hdls"] == ["SystemVerilog"]


def test_direct_rtl_with_empty_original_sources_uses_exact_top(tmp_path):
    inputs, root = _inputs(tmp_path, {"cpu.sv": "module cpu; endmodule"}, original=[])
    result = discover_direct_hdl(inputs, root)
    assert result["main_hdl"] == "SystemVerilog"
    assert result["hdl_evidence"]["method"] == "top_declaration"
    assert result["simulation_hdls"] == ["SystemVerilog"]


@pytest.mark.parametrize(("original", "reason"), [
    (None, "original_sources_absent"), ([], "original_sources_empty"),
    (["notes.scala"], "original_framework_unrecognized"),
])
def test_explicit_generator_without_framework_keeps_simulation_language(tmp_path, original, reason):
    files = {"cpu.sv": "module cpu; endmodule"}
    if original:
        files[original[0]] = "package ordinary\nclass Module"
    inputs, root = _inputs(tmp_path, files, original=original, generator=True)
    result = discover_direct_hdl(inputs, root)
    assert result["main_hdl"] is None
    assert result["generated_rtl"] is True
    assert result["simulation_hdls"] == ["SystemVerilog"]
    assert result["hdl_evidence"]["reason"] == reason


def test_authored_rtl_top_is_direct_evidence_with_separate_simulation_sources(tmp_path):
    inputs, root = _inputs(tmp_path, {
        "original.v": "module cpu; endmodule",
        "driver.sv": "module driver; endmodule",
    }, original=["original.v"])
    result = discover_direct_hdl(inputs, root)
    assert result["main_hdl"] == "Verilog"
    assert result["generated_rtl"] is False
    assert result["simulation_hdls"] == ["SystemVerilog"]
    assert result["hdl_evidence"]["source_role"] == "authored_original"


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
    assert inspect_static(argv) == 0
    saved = tmp_path / "reports" / "sample" / "sample_labels.json"
    assert json.loads(saved.read_text(encoding="utf-8"))["sample"]["main_hdl"] == "SystemVerilog"
    with pytest.raises(FileExistsError):
        inspect_static(argv)


def test_static_report_cli_rejects_mismatched_git_checkout_revision(tmp_path):
    _, root = _inputs(tmp_path, {"cpu.sv": "module cpu; endmodule"})
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(
        ["git", "-C", str(root), "-c", "user.name=Inspector", "-c", "user.email=test@example.invalid",
         "commit", "-qm", "fixture", "--allow-empty"],
        check=True,
    )
    reports = tmp_path / "reports"
    argv = ["--config", str(tmp_path / "sample.json"), "--source-root", str(root),
            "--source-revision", "abc123", "--frontend", "verilator",
            "--frontend-version", "5.054", "--reports-dir", str(reports)]
    with pytest.raises(ValueError, match="expected abc123"):
        inspect_static(argv)
    assert not reports.exists()
