"""Finite LICENSE-2C classification matrix for the original License plan §7.1.

Each row exercises the real `discover_licenses` pipeline end to end. Rows that
need configuration use authentic neutral `core-config/v1` 1.1.0 documents
resolved through `load_inspector_inputs`; nothing runs a simulator. Document
text expectations stay within the approved pinned full-text families of
`src/license_text_reference/` recorded in `docs/license_strict_verifier_checkpoint.md`,
so the strict whole-document verifier runs for real. Explicit SPDX declarations
in source headers may use any valid identifier, including IDs outside those
families. No row accepts a classifier score as an ID, an invented expression,
a source-count vote, or an incomplete scan reported as complete.
"""

import json
from pathlib import Path

import pytest
from licenseclassifier import identify_license

from src import license_discovery
from src.hdl_discovery import discover_direct_hdl
from src.neutral_input import load_inspector_inputs

_REFERENCE = Path(__file__).resolve().parents[1] / "src" / "license_text_reference"


def _reference(name: str) -> str:
    """One approved pinned full-text document, byte for byte."""
    return (_REFERENCE / name).read_text(encoding="utf-8")


def _checkout(tmp_path) -> Path:
    root = tmp_path / "checkout"
    root.mkdir()
    return root


def _inputs(tmp_path, root, key, files, top, *, source_files=None, sim_include=None):
    """Authentic neutral core-config/v1 1.1.0 inputs for one scenario."""
    source_sets = {"files": list(files)}
    if source_files is not None:
        source_sets["source_files"] = list(source_files)
    if sim_include:
        source_sets["stages"] = {"simulation": {"include": list(sim_include)}}
    path = tmp_path / f"{key}.json"
    path.write_text(json.dumps({
        "kind": "core-config", "schema_version": "1.1.0",
        "config_key": key, "name": key, "folder": "sample",
        "repository": "https://example.invalid/sample", "source_revision": "abc123",
        "source_sets": source_sets, "elaboration": {"top": top},
    }), encoding="utf-8")
    return load_inspector_inputs(path, source_root=root, source_revision="abc123",
                                 frontend="verilator", frontend_version="5.054", defaults={})


def _run(root, inputs, hdl):
    """One discovery plus a bounded same-input repeatability check."""
    result = license_discovery.discover_licenses(root, inputs, hdl)
    assert result == license_discovery.discover_licenses(root, inputs, hdl)
    return result


def _source(root, relative, header=""):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    prefix = header + "\n" if header else ""
    path.write_text(prefix + f"module {path.stem}; endmodule\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# Row: repository with only a root COPYING containing MIT.
# ---------------------------------------------------------------------------


def test_matrix_root_copying_mit_only(tmp_path):
    root = _checkout(tmp_path)
    (root / "COPYING").write_text(_reference("mit.txt"), encoding="utf-8")
    result = license_discovery.discover_licenses(root, None, None)
    assert result == license_discovery.discover_licenses(root, None, None)
    assert result["main_license"] == "MIT"
    assert result["license_status"] == "inferred"
    assert result["other_licenses"] == []
    evidence = result["license_evidence"]
    assert evidence["method"] == "root_license_document"
    assert evidence["paths"] == ["COPYING"]
    assert evidence["scope"] == "repository"
    assert evidence["scope_basis"] == "repository"
    assert evidence["scan_complete"]


# ---------------------------------------------------------------------------
# Row: core declares Apache-2.0; tests declare GPL-3.0-only.
# ---------------------------------------------------------------------------


def test_matrix_processor_apache_and_test_gpl_declarations(tmp_path):
    root = _checkout(tmp_path)
    _source(root, "rtl/core_top.sv", "// SPDX-License-Identifier: Apache-2.0")
    _source(root, "tests/test_core.sv", "// SPDX-License-Identifier: GPL-3.0-only")
    inputs = _inputs(tmp_path, root, "cfg", ["rtl/core_top.sv", "tests/test_core.sv"],
                     "core_top")
    result = _run(root, inputs, discover_direct_hdl(inputs, root))
    assert result["main_license"] == "Apache-2.0"
    assert result["license_status"] == "detected"
    assert result["other_licenses"] == ["GPL-3.0-only"]
    evidence = result["license_evidence"]
    assert evidence["method"] == "top_source_spdx"
    assert evidence["paths"] == ["rtl/core_top.sv"]
    assert evidence["source_revision"] == "abc123"
    assert evidence["scan_complete"]


# ---------------------------------------------------------------------------
# Row: MIT root repository; explicitly Apache-licensed CPU component.
# ---------------------------------------------------------------------------


def test_matrix_mit_root_with_explicit_apache_component(tmp_path):
    root = _checkout(tmp_path)
    (root / "LICENSE").write_text(_reference("mit.txt"), encoding="utf-8")
    (root / "core").mkdir()
    (root / "core" / "LICENSE").write_text(_reference("spdx-Apache-2.0.txt"),
                                           encoding="utf-8")
    _source(root, "core/rtl/top.sv")
    inputs = _inputs(tmp_path, root, "cfg", ["core/rtl/top.sv"], "top")
    result = _run(root, inputs, discover_direct_hdl(inputs, root))
    assert result["main_license"] == "Apache-2.0"
    assert result["license_status"] == "inferred"
    assert result["other_licenses"] == ["MIT"]
    evidence = result["license_evidence"]
    assert evidence["method"] == "component_license_document"
    assert evidence["paths"] == ["core/LICENSE"]
    assert evidence["scope"] == "processor"
    assert evidence["scope_basis"] == "top_declaration"
    assert evidence["scope_directories"] == ["core/rtl"]
    assert evidence["scan_complete"]


# ---------------------------------------------------------------------------
# Row: configured vendor files outnumber processor RTL files.
# ---------------------------------------------------------------------------


def test_matrix_vendor_heavy_dependencies_never_vote(tmp_path):
    root = _checkout(tmp_path)
    _source(root, "core/rtl/top.sv", "// SPDX-License-Identifier: MIT")
    vendor_files = []
    for index in range(4):
        relative = f"vendor/ip/lib_{index}.sv"
        _source(root, relative, "// SPDX-License-Identifier: GPL-3.0-only")
        vendor_files.append(relative)
    inputs = _inputs(tmp_path, root, "cfg", ["core/rtl/top.sv", *vendor_files], "top")
    result = _run(root, inputs, discover_direct_hdl(inputs, root))
    # The explicit processor declaration stays main despite the 4:1 count.
    assert result["main_license"] == "MIT"
    assert result["license_status"] == "detected"
    assert result["other_licenses"] == ["GPL-3.0-only"]
    evidence = result["license_evidence"]
    assert evidence["method"] == "top_source_spdx"
    assert evidence["paths"] == ["core/rtl/top.sv"]
    # The declared top anchors the processor scope on its own chain; the
    # vendor file count never selects a scope or a main license.
    assert evidence["scope_basis"] == "top_declaration"
    assert evidence["scope_directories"] == ["core/rtl"]
    assert evidence["scope"] == "processor"
    assert evidence["source_headers"]["scanned_count"] == 5
    assert evidence["scan_complete"]


# ---------------------------------------------------------------------------
# Row: two separately licensed CPU components selected by different configs.
# ---------------------------------------------------------------------------


def test_matrix_two_monorepo_configurations(tmp_path):
    root = _checkout(tmp_path)
    (root / "LICENSE").write_text(_reference("spdx-BSD-2-Clause.txt"), encoding="utf-8")
    (root / "core_a").mkdir()
    (root / "core_a" / "LICENSE").write_text(_reference("mit.txt"), encoding="utf-8")
    _source(root, "core_a/rtl/top_a.sv")
    (root / "core_b").mkdir()
    (root / "core_b" / "LICENSE").write_text(_reference("spdx-Apache-2.0.txt"),
                                             encoding="utf-8")
    _source(root, "core_b/rtl/top_b.sv")

    for key, top, component, expected, others in (
        ("cfg_a", "top_a", "core_a", "MIT", ["Apache-2.0", "BSD-2-Clause"]),
        ("cfg_b", "top_b", "core_b", "Apache-2.0", ["BSD-2-Clause", "MIT"]),
    ):
        inputs = _inputs(tmp_path, root, key, [f"{component}/rtl/{top}.sv"], top)
        result = _run(root, inputs, discover_direct_hdl(inputs, root))
        assert result["main_license"] == expected, key
        assert result["license_status"] == "inferred", key
        assert result["other_licenses"] == others, key
        evidence = result["license_evidence"]
        assert evidence["scope_basis"] == "top_declaration", key
        assert evidence["scope_directories"] == [f"{component}/rtl"], key
        assert evidence["paths"] == [f"{component}/LICENSE"], key
        assert evidence["scan_complete"], key


# ---------------------------------------------------------------------------
# Rows: explicit MIT OR Apache-2.0 / MIT AND Apache-2.0 / Apache-2.0 WITH SHL-2.1.
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("expression", [
    "MIT OR Apache-2.0",
    "MIT AND Apache-2.0",
    "Apache-2.0 WITH SHL-2.1",
])
def test_matrix_explicit_expression_preserved(tmp_path, expression):
    root = _checkout(tmp_path)
    _source(root, "rtl/cpu.sv", f"// SPDX-License-Identifier: {expression}")
    inputs = _inputs(tmp_path, root, "cfg", ["rtl/cpu.sv"], "cpu")
    result = _run(root, inputs, discover_direct_hdl(inputs, root))
    # The declared expression stays one expression; it is never split into
    # independent licenses nor reinterpreted.
    assert result["main_license"] == expression
    assert result["license_status"] == "detected"
    assert result["other_licenses"] == []
    evidence = result["license_evidence"]
    assert evidence["method"] == "top_source_spdx"
    assert evidence["paths"] == ["rtl/cpu.sv"]
    assert "main_candidates" not in evidence


# ---------------------------------------------------------------------------
# Row: two distinct license texts without relationship declaration.
# ---------------------------------------------------------------------------


def test_matrix_independent_texts_do_not_invent_expression(tmp_path):
    root = _checkout(tmp_path)
    (root / "LICENSE").write_text(
        _reference("mit.txt") + "\n" + _reference("spdx-Apache-2.0.txt"),
        encoding="utf-8")
    result = license_discovery.discover_licenses(root, None, None)
    assert result == license_discovery.discover_licenses(root, None, None)
    # Both verified texts plausibly apply, so the result is ambiguous and no
    # operator is manufactured between them.
    assert result["main_license"] is None
    assert result["license_status"] == "ambiguous"
    assert result["license_evidence"]["main_candidates"] == ["Apache-2.0", "MIT"]
    assert result["other_licenses"] == ["Apache-2.0", "MIT"]
    for candidate in result["license_evidence"]["main_candidates"]:
        assert " OR " not in candidate
        assert " AND " not in candidate
        assert " WITH " not in candidate
    assert result["license_evidence"]["scan_complete"]


# ---------------------------------------------------------------------------
# Row: valid source-header declarations without license document.
# ---------------------------------------------------------------------------


def test_matrix_top_header_without_documents(tmp_path):
    root = _checkout(tmp_path)
    _source(root, "rtl/cpu.sv", "// SPDX-License-Identifier: MIT")
    inputs = _inputs(tmp_path, root, "cfg", ["rtl/cpu.sv"], "cpu")
    result = _run(root, inputs, discover_direct_hdl(inputs, root))
    assert result["main_license"] == "MIT"
    assert result["license_status"] == "detected"
    assert result["other_licenses"] == []
    evidence = result["license_evidence"]
    assert evidence["method"] == "top_source_spdx"
    assert evidence["paths"] == ["rtl/cpu.sv"]
    assert evidence["scope"] == "processor"
    assert evidence["scan_complete"]
    assert evidence["unreadable_paths"] == []
    assert evidence["unrecognized_paths"] == []


# ---------------------------------------------------------------------------
# Row: header-only license in unrelated repository source.
# ---------------------------------------------------------------------------


def test_matrix_header_only_unrelated_repository_sources(tmp_path):
    root = _checkout(tmp_path)
    _source(root, "rtl/cpu.sv", "// SPDX-License-Identifier: Apache-2.0")
    _source(root, "vendor/copier.sv", "// SPDX-License-Identifier: GPL-2.0-only")
    inputs = _inputs(tmp_path, root, "cfg", ["rtl/cpu.sv"], "cpu")
    result = _run(root, inputs, discover_direct_hdl(inputs, root))
    # The unconfigured header is inventory only and never promoted to main.
    assert result["main_license"] == "Apache-2.0"
    assert result["license_status"] == "detected"
    assert result["other_licenses"] == ["GPL-2.0-only"]
    repository = result["license_evidence"]["repository_headers"]
    assert repository["scan_complete"]
    assert repository["expressions"] == [
        {"expression": "GPL-2.0-only", "paths": ["vendor/copier.sv"],
         "path_count": 1, "source_roles": ["repository_unconfigured"]},
    ]

    # Without any stronger declaration, the same header-only evidence still
    # never selects a main license.
    _source(root, "rtl/cpu.sv")
    result = _run(root, inputs, discover_direct_hdl(inputs, root))
    assert result["main_license"] is None
    assert result["license_status"] == "undetected"
    assert result["other_licenses"] == ["GPL-2.0-only"]


# ---------------------------------------------------------------------------
# Row: modified MIT text adding substantive restrictions.
# ---------------------------------------------------------------------------


def test_matrix_modified_mit_remains_unresolved(tmp_path):
    root = _checkout(tmp_path)
    modified = _reference("mit.txt") + "\nUse for military purposes is prohibited.\n"
    (root / "COPYING").write_text(modified, encoding="utf-8")
    _source(root, "rtl/cpu.sv")
    inputs = _inputs(tmp_path, root, "cfg", ["rtl/cpu.sv"], "cpu")
    result = _run(root, inputs, discover_direct_hdl(inputs, root))
    # The raw classifier still nominates MIT from the partial match, but the
    # pinned full-text verifier rejects the document: it stays unresolved and
    # is never reported as ordinary MIT.
    assert [match.id for match in identify_license(modified)] == ["MIT"]
    assert result["main_license"] is None
    assert result["license_status"] == "unrecognized"
    assert result["other_licenses"] == []
    evidence = result["license_evidence"]
    assert evidence["method"] == "unrecognized_scoped_documents"
    assert evidence["paths"] == ["COPYING"]
    assert evidence["unrecognized_paths"] == ["COPYING"]
    assert evidence["scan_complete"]


# ---------------------------------------------------------------------------
# Row: conflicting explicit processor declarations.
# ---------------------------------------------------------------------------


def test_matrix_conflicting_top_declarations_stay_ambiguous(tmp_path):
    root = _checkout(tmp_path)
    path = root / "rtl"
    path.mkdir()
    (path / "cpu.sv").write_text(
        "// SPDX-License-Identifier: MIT\n"
        "// SPDX-License-Identifier: Apache-2.0\n"
        "module cpu; endmodule\n", encoding="utf-8")
    inputs = _inputs(tmp_path, root, "cfg", ["rtl/cpu.sv"], "cpu")
    result = _run(root, inputs, discover_direct_hdl(inputs, root))
    assert result["main_license"] is None
    assert result["license_status"] == "ambiguous"
    assert result["other_licenses"] == ["Apache-2.0", "MIT"]
    evidence = result["license_evidence"]
    assert evidence["method"] == "invalid_or_conflicting_top_spdx"
    assert evidence["main_candidates"] == ["Apache-2.0", "MIT"]
    assert evidence["paths"] == ["rtl/cpu.sv"]
    assert evidence["scan_complete"]


# ---------------------------------------------------------------------------
# Row: unrecognized relevant license document.
# ---------------------------------------------------------------------------


def test_matrix_unrecognized_relevant_document(tmp_path):
    root = _checkout(tmp_path)
    (root / "LICENSE").write_text(
        "This repository is provided as-is for evaluation purposes.\n",
        encoding="utf-8")
    _source(root, "rtl/cpu.sv")
    inputs = _inputs(tmp_path, root, "cfg", ["rtl/cpu.sv"], "cpu")
    result = _run(root, inputs, discover_direct_hdl(inputs, root))
    assert result["main_license"] is None
    assert result["license_status"] == "unrecognized"
    assert result["other_licenses"] == []
    evidence = result["license_evidence"]
    assert evidence["method"] == "unrecognized_scoped_documents"
    assert evidence["paths"] == ["LICENSE"]
    assert evidence["unrecognized_paths"] == ["LICENSE"]

    # With other sufficient applicable evidence (a valid top declaration),
    # the unrecognized document does not suppress the resolvable main.
    _source(root, "rtl/cpu.sv", "// SPDX-License-Identifier: Apache-2.0")
    result = _run(root, inputs, discover_direct_hdl(inputs, root))
    assert result["main_license"] == "Apache-2.0"
    assert result["license_status"] == "detected"
    assert result["license_evidence"]["unrecognized_paths"] == ["LICENSE"]


# ---------------------------------------------------------------------------
# Row: no licensing evidence.
# ---------------------------------------------------------------------------


def test_matrix_recognized_and_unresolved_same_tier_documents_do_not_infer_main(tmp_path):
    root = _checkout(tmp_path)
    (root / "LICENSE.Apache").write_text(_reference("spdx-Apache-2.0.txt"),
                                          encoding="utf-8")
    (root / "LICENSE.Restricted").write_text(
        "Additional terms prohibit commercial use.\n", encoding="utf-8")
    _source(root, "rtl/cpu.sv")
    inputs = _inputs(tmp_path, root, "cfg", ["rtl/cpu.sv"], "cpu")
    result = _run(root, inputs, discover_direct_hdl(inputs, root))
    assert result["main_license"] is None
    assert result["license_status"] == "ambiguous"
    assert result["license_evidence"]["method"] == "incomplete_scoped_documents"
    assert result["license_evidence"]["paths"] == ["LICENSE.Apache", "LICENSE.Restricted"]
    assert result["license_evidence"]["main_candidates"] == ["Apache-2.0"]
    assert result["license_evidence"]["unrecognized_paths"] == ["LICENSE.Restricted"]
    assert result["other_licenses"] == ["Apache-2.0"]


def test_matrix_no_evidence_is_undetected(tmp_path):
    root = _checkout(tmp_path)
    _source(root, "rtl/cpu.sv")
    inputs = _inputs(tmp_path, root, "cfg", ["rtl/cpu.sv"], "cpu")
    result = _run(root, inputs, discover_direct_hdl(inputs, root))
    assert result["main_license"] is None
    assert result["license_status"] == "undetected"
    assert result["other_licenses"] == []
    evidence = result["license_evidence"]
    assert evidence["method"] == "none"
    assert evidence["scan_complete"]


# ---------------------------------------------------------------------------
# Row: one unreadable document among readable documents.
# ---------------------------------------------------------------------------


def test_matrix_unreadable_document_keeps_useful_evidence(tmp_path):
    root = _checkout(tmp_path)
    (root / "LICENSE").write_text(_reference("mit.txt"), encoding="utf-8")
    (root / "COPYING").write_bytes(b"\xff\xfe not decodable license material")
    _source(root, "rtl/cpu.sv")
    inputs = _inputs(tmp_path, root, "cfg", ["rtl/cpu.sv"], "cpu")
    result = _run(root, inputs, discover_direct_hdl(inputs, root))
    # The readable document still supplies the useful result, and the scan is
    # honestly marked incomplete.
    assert result["main_license"] == "MIT"
    assert result["license_status"] == "inferred"
    assert result["other_licenses"] == []
    evidence = result["license_evidence"]
    assert evidence["unreadable_paths"] == ["COPYING"]
    assert not evidence["scan_complete"]


# ---------------------------------------------------------------------------
# Row: generated RTL without header; clear original component declaration.
# ---------------------------------------------------------------------------


def test_matrix_generated_sources_without_header_use_original_evidence(tmp_path):
    root = _checkout(tmp_path)
    (root / "core_a").mkdir()
    (root / "core_a" / "LICENSE").write_text(_reference("spdx-Apache-2.0.txt"),
                                             encoding="utf-8")
    _source(root, "core_a/rtl/top_a.sv")
    _source(root, "core_a/gen/generated_top.sv")
    inputs = _inputs(tmp_path, root, "cfg", ["core_a/rtl/top_a.sv"], "top_a",
                     source_files=["core_a/rtl/top_a.sv"],
                     sim_include=["core_a/gen/generated_top.sv"])
    result = _run(root, inputs, discover_direct_hdl(inputs, root))
    # The original component declaration supplies the main license; the
    # header-less generated sources contribute no invented expression.
    assert result["main_license"] == "Apache-2.0"
    assert result["license_status"] == "inferred"
    assert result["other_licenses"] == []
    evidence = result["license_evidence"]
    assert evidence["method"] == "component_license_document"
    assert evidence["paths"] == ["core_a/LICENSE"]
    headers = evidence["source_headers"]
    assert headers["scanned_count"] == 2
    assert headers["expression_count"] == 0
    assert headers["read_error_count"] == 0
    assert evidence["scan_complete"]


# ---------------------------------------------------------------------------
# Row: missing config or unavailable top-module path.
# ---------------------------------------------------------------------------


def test_matrix_missing_config_and_unavailable_top(tmp_path):
    root = _checkout(tmp_path)
    (root / "LICENSE").write_text(_reference("mit.txt"), encoding="utf-8")
    _source(root, "core/rtl/cpu.sv")

    # No configuration at all: repository-level evidence is retained.
    result = license_discovery.discover_licenses(root, None, None)
    assert result == license_discovery.discover_licenses(root, None, None)
    assert result["main_license"] == "MIT"
    assert result["license_status"] == "inferred"
    evidence = result["license_evidence"]
    assert evidence["scope"] == "repository"
    assert evidence["scope_basis"] == "repository"
    assert evidence["scope_directories"] == []

    # A configuration whose declared top module is unavailable keeps the
    # repository-level evidence and discloses the reduced scope.
    inputs = _inputs(tmp_path, root, "cfg", ["core/rtl/cpu.sv"], "absent_top")
    hdl = discover_direct_hdl(inputs, root)
    assert hdl["hdl_status"] != "detected"
    result = _run(root, inputs, hdl)
    assert result["main_license"] == "MIT"
    assert result["license_status"] == "inferred"
    assert result["other_licenses"] == []
    evidence = result["license_evidence"]
    assert evidence["method"] == "root_license_document"
    assert evidence["scope_basis"] == "configured_sources"
    assert evidence["scope_directories"] == ["core/rtl"]
    assert evidence["scan_complete"]


# ---------------------------------------------------------------------------
# Row: same expression repeated in many documents.
# ---------------------------------------------------------------------------


def test_matrix_repeated_expression_deduplicates(tmp_path):
    root = _checkout(tmp_path)
    mit = _reference("mit.txt")
    (root / "LICENSE").write_text(mit, encoding="utf-8")
    (root / "COPYING").write_text(mit, encoding="utf-8")
    (root / "NOTICE").write_text(mit, encoding="utf-8")
    _source(root, "rtl/cpu.sv")
    inputs = _inputs(tmp_path, root, "cfg", ["rtl/cpu.sv"], "cpu")
    result = _run(root, inputs, discover_direct_hdl(inputs, root))
    # One stable, deduplicated main license; the repetition never duplicates
    # candidates or other licenses.
    assert result["main_license"] == "MIT"
    assert result["license_status"] == "inferred"
    assert result["other_licenses"] == []
    evidence = result["license_evidence"]
    assert evidence["method"] == "root_license_document"
    assert evidence["paths"] == ["COPYING", "LICENSE", "NOTICE"]
    assert "main_candidates" not in evidence
    assert evidence["scan_complete"]
