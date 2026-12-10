"""Scoped license selection and reference comparison with synthetic sources."""

import json

import pytest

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
    assert result["license_evidence"]["scope"] == "repository"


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
    root, _, _ = _fixture(tmp_path)
    generator = root / "rtl" / "Generator.scala"
    generator.write_text("// SPDX-License-Identifier: Apache-2.0\nclass Generator")
    (root / "LICENSE").write_text("root text")
    monkeypatch.setattr(license_discovery, "_document_ids", lambda _: ["MIT"])
    evidence = {
        "hdl_status": "detected",
        "hdl_evidence": {"method": "original_source_framework", "paths": ["rtl/Generator.scala"]},
    }
    result = license_discovery.discover_licenses(
        root, None, evidence, fallback_sources={"source_files": ["rtl/Generator.scala"]},
        source_revision="abc123",
    )
    assert result["main_license"] == "MIT"
    assert result["other_licenses"] == ["Apache-2.0"]
    assert result["license_evidence"]["scope"] == "repository"
    assert result["license_evidence"]["source_revision"] == "abc123"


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


def test_configured_header_only_dependencies_are_inventoried_without_main_conflict(tmp_path):
    root, _, _ = _fixture(tmp_path, header="// SPDX-License-Identifier: MIT")
    (root / "vendor").mkdir()
    (root / "vendor" / "dependency.sv").write_text(
        "/* SPDX-License-Identifier: Apache-2.0 WITH SHL-2.1 */\nmodule dependency; endmodule"
    )
    (root / "vendor" / "excluded.sv").write_text("// SPDX-License-Identifier: GPL-3.0-only")
    (root / "rtl" / "build.py").write_text("# SPDX-License-Identifier: BSD-2-Clause\nprint('helper')")
    (root / "README.md").write_text("An example mentions SPDX-License-Identifier: Zlib")
    config = tmp_path / "sample.json"
    document = json.loads(config.read_text())
    document["source_sets"] = {
        "files": ["rtl/cpu.sv", "vendor/dependency.sv", "vendor/excluded.sv"],
        "stages": {"simulation": {"exclude": ["vendor/excluded.sv"]}},
        "source_files": ["rtl/build.py", "rtl/cpu.sv", "rtl/build.py"],
    }
    config.write_text(json.dumps(document))
    inputs = load_inspector_inputs(config, source_root=root, source_revision="abc123",
                                   frontend="verilator", frontend_version="5.054", defaults={})

    labels = license_discovery.discover_licenses(root, inputs, discover_direct_hdl(inputs, root))
    assert labels["main_license"] == "MIT"
    # The stage-excluded file is absent from every configured source list, so
    # the repository scan inventories its header without a configured role.
    assert labels["other_licenses"] == ["Apache-2.0 WITH SHL-2.1", "BSD-2-Clause", "GPL-3.0-only"]
    evidence = labels["license_evidence"]
    assert evidence["source_revision"] == "abc123"
    assert evidence["scan_complete"]
    headers = evidence["source_headers"]
    assert headers["scanned_count"] == 3
    assert headers["expressions"] == [
        {"expression": "Apache-2.0 WITH SHL-2.1", "paths": ["vendor/dependency.sv"],
         "path_count": 1, "source_roles": ["simulation"]},
        {"expression": "BSD-2-Clause", "paths": ["rtl/build.py"],
         "path_count": 1, "source_roles": ["authored_original"]},
        {"expression": "MIT", "paths": ["rtl/cpu.sv"], "path_count": 1,
         "source_roles": ["authored_original", "processor_top", "simulation"]},
    ]
    repository = evidence["repository_headers"]
    assert repository["scanned_count"] == 1
    assert repository["expressions"] == [
        {"expression": "GPL-3.0-only", "paths": ["vendor/excluded.sv"],
         "path_count": 1, "source_roles": ["repository_unconfigured"]},
    ]


def test_unconfigured_repository_header_is_inventory_never_main(tmp_path, monkeypatch):
    root, inputs, hdl = _fixture(tmp_path)
    (root / "vendor").mkdir()
    (root / "vendor" / "copier.sv").write_text(
        "// SPDX-License-Identifier: GPL-2.0-only\nmodule copier; endmodule"
    )
    (root / "LICENSE").write_text("root text")
    monkeypatch.setattr(license_discovery, "_document_ids", lambda _: ["MIT"])
    result = license_discovery.discover_licenses(root, inputs, hdl)
    assert result["main_license"] == "MIT"
    assert result["license_status"] == "inferred"
    assert result["other_licenses"] == ["GPL-2.0-only"]
    repository = result["license_evidence"]["repository_headers"]
    assert repository["scan_complete"]
    assert repository["expressions"] == [
        {"expression": "GPL-2.0-only", "paths": ["vendor/copier.sv"],
         "path_count": 1, "source_roles": ["repository_unconfigured"]},
    ]
    # Without any document or top declaration, the same header-only tag is
    # still inventory and never selects a main license.
    (root / "LICENSE").unlink()
    result = license_discovery.discover_licenses(root, inputs, hdl)
    assert result["main_license"] is None
    assert result["license_status"] == "undetected"
    assert result["other_licenses"] == ["GPL-2.0-only"]


def test_repository_scan_prunes_symlinks_and_bounds_candidates(tmp_path, monkeypatch):
    root, inputs, hdl = _fixture(tmp_path)
    (root / "build").mkdir()
    (root / "build" / "generated.sv").write_text("// SPDX-License-Identifier: GPL-3.0-only\n")
    result = license_discovery.discover_licenses(root, inputs, hdl)
    assert result["other_licenses"] == []
    assert result["license_evidence"]["repository_headers"]["scan_complete"]

    (root / "vendor").mkdir()
    (root / "vendor" / "real.sv").write_text("// SPDX-License-Identifier: Apache-2.0\n")
    (root / "vendor" / "alias.sv").symlink_to("real.sv")
    (root / "vendor" / "linked").symlink_to(root / "rtl", target_is_directory=True)
    result = license_discovery.discover_licenses(root, inputs, hdl)
    assert result["other_licenses"] == ["Apache-2.0"]
    repository = result["license_evidence"]["repository_headers"]
    assert repository["scanned_count"] == 1
    assert repository["symlink_path_count"] == 2
    assert not repository["scan_complete"]
    assert not result["license_evidence"]["scan_complete"]

    (root / "aaa.sv").write_text("// SPDX-License-Identifier: BSD-2-Clause\n")
    monkeypatch.setattr(license_discovery, "_MAX_REPO_SOURCE_PATHS", 1)
    result = license_discovery.discover_licenses(root, inputs, hdl)
    repository = result["license_evidence"]["repository_headers"]
    assert result["other_licenses"] == ["BSD-2-Clause"]
    assert repository["scanned_count"] == 1
    assert repository["skipped_path_count"] == 1
    assert not repository["scan_complete"]


def test_repository_scan_stops_at_traversal_entry_budget(tmp_path, monkeypatch):
    root, inputs, hdl = _fixture(tmp_path)
    # Checkout layout: root has no files, rtl/ holds the configured cpu.sv,
    # and each added directory contributes two traversal entries.
    (root / "a_dir").mkdir()
    (root / "a_dir" / "aaa.sv").write_text("// SPDX-License-Identifier: GPL-2.0-only\n")
    (root / "z_dir").mkdir()
    (root / "z_dir" / "zzz.sv").write_text("// SPDX-License-Identifier: GPL-3.0-only\n")
    result = license_discovery.discover_licenses(root, inputs, hdl)
    repository = result["license_evidence"]["repository_headers"]
    assert result["other_licenses"] == ["GPL-2.0-only", "GPL-3.0-only"]
    assert repository["scan_complete"]
    assert not repository["traversal_limit_reached"]

    # Budget 5 covers root (1 entry), a_dir (+2) and rtl (+2), then stops
    # before z_dir at the fixed sorted walk point.
    monkeypatch.setattr(license_discovery, "_MAX_REPO_VISIT_ENTRIES", 5)
    limited = license_discovery.discover_licenses(root, inputs, hdl)
    repository = limited["license_evidence"]["repository_headers"]
    assert repository["traversal_limit_reached"]
    assert repository["traversal_visited_entries"] == 5
    assert not repository["scan_complete"]
    assert not limited["license_evidence"]["scan_complete"]
    assert limited["other_licenses"] == ["GPL-2.0-only"]
    assert repository["scanned_count"] == 1
    assert repository["expressions"] == [
        {"expression": "GPL-2.0-only", "paths": ["a_dir/aaa.sv"],
         "path_count": 1, "source_roles": ["repository_unconfigured"]},
    ]
    # The truncated walk is deterministic: a repeated scan is identical.
    assert limited == license_discovery.discover_licenses(root, inputs, hdl)


def test_distinct_top_spdx_declarations_remain_separate_candidates(tmp_path):
    root, inputs, hdl = _fixture(
        tmp_path, header="// SPDX-License-Identifier: MIT\n// SPDX-License-Identifier: BSD-3-Clause",
    )

    labels = license_discovery.discover_licenses(root, inputs, hdl)
    assert labels["main_license"] is None
    assert labels["license_status"] == "ambiguous"
    assert labels["other_licenses"] == ["BSD-3-Clause", "MIT"]
    assert labels["license_evidence"]["main_candidates"] == ["BSD-3-Clause", "MIT"]
    assert labels["license_evidence"]["paths"] == ["rtl/cpu.sv"]


def test_incomplete_top_header_does_not_promote_known_tag_to_main(tmp_path):
    root, inputs, hdl = _fixture(tmp_path, header="// SPDX-License-Identifier: MIT")
    (root / "rtl" / "cpu.sv").write_bytes(
        b"// SPDX-License-Identifier: MIT\n// \xff\nmodule cpu; endmodule\n"
    )

    labels = license_discovery.discover_licenses(root, inputs, hdl)
    assert labels["main_license"] is None
    assert labels["license_status"] == "ambiguous"
    assert labels["other_licenses"] == ["MIT"]
    assert labels["license_evidence"]["main_candidates"] == ["MIT"]
    assert not labels["license_evidence"]["scan_complete"]


def test_top_is_scanned_before_dependency_budget(tmp_path, monkeypatch):
    root, _, hdl = _fixture(tmp_path, header="// SPDX-License-Identifier: MIT")
    (root / "aaa.sv").write_text("// SPDX-License-Identifier: BSD-2-Clause")
    monkeypatch.setattr(license_discovery, "_MAX_SOURCE_PATHS", 1)

    labels = license_discovery.discover_licenses(
        root, None, hdl, fallback_sources={"rtl_files": ["aaa.sv", "rtl/cpu.sv"]},
    )
    assert labels["main_license"] == "MIT"
    assert labels["other_licenses"] == []
    assert not labels["license_evidence"]["scan_complete"]
    assert labels["license_evidence"]["source_headers"]["skipped_path_count"] == 1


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


def test_monorepo_configurations_select_their_scoped_evidence(tmp_path, monkeypatch):
    root = tmp_path / "checkout"
    (root / "core_a" / "rtl").mkdir(parents=True)
    (root / "core_b" / "rtl").mkdir(parents=True)
    (root / "LICENSE").write_text("root license text")
    (root / "core_a" / "LICENSE").write_text("component A license")
    (root / "core_b" / "LICENSE").write_text("component B license")
    (root / "core_a" / "rtl" / "top_a.sv").write_text("module top_a; endmodule")
    (root / "core_b" / "rtl" / "top_b.sv").write_text("module top_b; endmodule")

    def fake_ids(path):
        component = path.parent.name
        return {"core_a": ["Apache-2.0"], "core_b": ["MIT"]}.get(component, ["BSD-3-Clause"])

    monkeypatch.setattr(license_discovery, "_document_ids", fake_ids)

    def config_for(key, files, top):
        config = tmp_path / f"{key}.json"
        config.write_text(json.dumps({
            "kind": "core-config", "schema_version": "1.1.0",
            "config_key": key, "name": key, "folder": "sample",
            "repository": "https://example.invalid/monorepo", "source_revision": "abc123",
            "source_sets": {"files": files}, "elaboration": {"top": top},
        }), encoding="utf-8")
        return load_inspector_inputs(config, source_root=root, source_revision="abc123",
                                     frontend="verilator", frontend_version="5.054", defaults={})

    for key, files, top, expected, candidate in (
        ("cfg_a", ["core_a/rtl/top_a.sv"], "top_a", "Apache-2.0", "core_a"),
        ("cfg_b", ["core_b/rtl/top_b.sv"], "top_b", "MIT", "core_b"),
    ):
        inputs = config_for(key, files, top)
        result = license_discovery.discover_licenses(
            root, inputs, discover_direct_hdl(inputs, root))
        assert result["main_license"] == expected
        assert result["license_status"] == "inferred"
        evidence = result["license_evidence"]
        assert evidence["scope"] == "processor"
        assert evidence["scope_basis"] == "top_declaration"
        assert evidence["scope_directories"] == [f"{candidate}/rtl"]
        assert evidence["paths"] == [f"{candidate}/LICENSE"]
        # The other component and the root documents stay inventory only.
        others = [i for i in result["other_licenses"] if i != expected]
        assert sorted(others) == sorted(
            {"BSD-3-Clause", "Apache-2.0", "MIT"} - {expected})
        # Scope resolution is deterministic for repeated runs.
        assert result == license_discovery.discover_licenses(
            root, inputs, discover_direct_hdl(inputs, root))


def test_component_scope_without_top_and_dependency_divergence(tmp_path, monkeypatch):
    root = tmp_path / "checkout"
    (root / "core_a" / "rtl").mkdir(parents=True)
    (root / "vendor" / "ip").mkdir(parents=True)
    (root / "LICENSE").write_text("root license text")
    (root / "core_a" / "LICENSE").write_text("component A license")
    (root / "core_a" / "rtl" / "top_a.sv").write_text("module top_a; endmodule")
    (root / "core_a" / "rtl" / "aux_a.sv").write_text("module aux_a; endmodule")

    def fake_ids(path):
        return {"core_a": ["Apache-2.0"]}.get(path.parent.name, ["BSD-3-Clause"])

    monkeypatch.setattr(license_discovery, "_document_ids", fake_ids)

    # The declared top module is absent, so no top source anchors the scope.
    config = tmp_path / "cfg.json"
    config.write_text(json.dumps({
        "kind": "core-config", "schema_version": "1.1.0",
        "config_key": "cfg", "name": "cfg", "folder": "sample",
        "repository": "https://example.invalid/monorepo", "source_revision": "abc123",
        "source_sets": {"files": ["core_a/rtl/top_a.sv", "core_a/rtl/aux_a.sv"]},
        "elaboration": {"top": "absent_top"},
    }), encoding="utf-8")
    inputs = load_inspector_inputs(config, source_root=root, source_revision="abc123",
                                   frontend="verilator", frontend_version="5.054", defaults={})
    result = license_discovery.discover_licenses(root, inputs, discover_direct_hdl(inputs, root))
    assert result["main_license"] == "Apache-2.0"
    assert result["license_status"] == "inferred"
    evidence = result["license_evidence"]
    assert evidence["scope_basis"] == "configured_sources"
    assert evidence["scope_directories"] == ["core_a/rtl"]
    assert evidence["paths"] == ["core_a/LICENSE"]
    assert evidence["scope"] == "processor"

    # Configured dependencies that diverge from the component widen the
    # shared scope back to the repository; their count never votes.
    for index in range(4):
        (root / "vendor" / "ip" / f"lib_{index}.sv").write_text("module lib; endmodule")
    (root / "vendor" / "COPYING").write_text("vendor dependency license")
    monkeypatch.setattr(license_discovery, "_document_ids",
                        lambda path: ["GPL-3.0-only"] if path.parent.name == "vendor"
                        else fake_ids(path))
    wide = tmp_path / "cfg_wide.json"
    wide.write_text(json.dumps({
        "kind": "core-config", "schema_version": "1.1.0",
        "config_key": "cfg_wide", "name": "cfg_wide", "folder": "sample",
        "repository": "https://example.invalid/monorepo", "source_revision": "abc123",
        "source_sets": {"files": ["core_a/rtl/top_a.sv", "core_a/rtl/aux_a.sv",
                                  "vendor/ip/lib_0.sv", "vendor/ip/lib_1.sv",
                                  "vendor/ip/lib_2.sv", "vendor/ip/lib_3.sv"]},
        "elaboration": {"top": "absent_top"},
    }), encoding="utf-8")
    wide_inputs = load_inspector_inputs(wide, source_root=root, source_revision="abc123",
                                        frontend="verilator", frontend_version="5.054", defaults={})
    result = license_discovery.discover_licenses(
        root, wide_inputs, discover_direct_hdl(wide_inputs, root))
    assert result["main_license"] == "BSD-3-Clause"
    evidence = result["license_evidence"]
    assert evidence["scope_basis"] == "repository"
    assert evidence["scope_directories"] == []
    assert evidence["paths"] == ["LICENSE"]
    assert evidence["scope"] == "repository"
    # The component and vendor documents remain inventory, never a main claim.
    assert result["other_licenses"] == ["Apache-2.0", "GPL-3.0-only"]


def test_missing_and_generated_prepared_paths_stay_partial(tmp_path, monkeypatch):
    root = tmp_path / "checkout"
    (root / "core_a" / "rtl").mkdir(parents=True)
    (root / "core_a" / "LICENSE").write_text("component A license")
    monkeypatch.setattr(license_discovery, "_document_ids", lambda _: ["Apache-2.0"])

    # Missing prepared files: the declared paths still anchor the component
    # scope, the header scan reports the gaps, and nothing is invented.
    result = license_discovery.discover_licenses(
        root, None, None,
        fallback_sources={"source_files": ["core_a/rtl/ghost.sv"],
                          "rtl_files": ["core_a/rtl/ghost.sv"]},
        source_revision="abc123")
    assert result["main_license"] == "Apache-2.0"  # the real component document
    evidence = result["license_evidence"]
    assert evidence["scope_basis"] == "configured_sources"
    assert evidence["scope_directories"] == ["core_a/rtl"]
    assert not evidence["scan_complete"]
    assert evidence["source_headers"]["read_errors"] == {"core_a/rtl/ghost.sv": "missing"}

    # Without any license document or readable header, the same missing
    # configuration yields no main license rather than an invented one.
    (root / "core_a" / "LICENSE").unlink()
    result = license_discovery.discover_licenses(
        root, None, None,
        fallback_sources={"rtl_files": ["core_a/rtl/ghost.sv"]},
        source_revision="abc123")
    assert result["main_license"] is None
    assert result["license_status"] == "undetected"
    assert not result["license_evidence"]["scan_complete"]

    # A generated-style closure without originals keeps scanning bounded and
    # honest: scope resolves from the configured paths, no crash, no main.
    (root / "sim").mkdir()
    (root / "sim" / "gen_top.sv").write_text("module gen_top; endmodule")
    result = license_discovery.discover_licenses(
        root, None, None, fallback_sources={"rtl_files": ["sim/gen_top.sv"]},
        source_revision="abc123")
    assert result["main_license"] is None
    evidence = result["license_evidence"]
    assert evidence["scope_basis"] == "configured_sources"
    assert evidence["scope_directories"] == ["sim"]
    assert evidence["scan_complete"]


def test_readme_licensing_section_is_bounded_fallback_evidence(tmp_path):
    root, inputs, hdl = _fixture(tmp_path)
    (root / "README.md").write_text(
        "# Sample\nAn example mentions Apache-2.0.\n"
        "## License\n```text\nLicense: BSD-3-Clause\n```\n"
        "This project is licensed under MIT.\n"
        "## Usage\nSPDX-License-Identifier appears in an example.\n",
        encoding="utf-8",
    )
    result = license_discovery.discover_licenses(root, inputs, hdl)
    assert result["main_license"] == "MIT"
    assert result["license_evidence"]["method"] == "readme_license_notice"
    assert result["license_evidence"]["paths"] == ["README.md"]
    assert result["license_evidence"]["readme_sections"]["entries"] == [
        {"path": "README.md", "scope": "repository", "method": "explicit_notice",
         "section": "license", "status": "recognized", "expression": "MIT"},
    ]


def test_incidental_readme_mention_and_unrelated_component_do_not_set_main(tmp_path):
    root, inputs, hdl = _fixture(tmp_path)
    (root / "README.md").write_text(
        "# Sample\nThis software supports projects using MIT.\n"
        "See SPDX-License-Identifier: Apache-2.0 in the examples.\n", encoding="utf-8",
    )
    (root / "vendor").mkdir()
    (root / "vendor" / "README.md").write_text(
        "## License\nThis project is licensed under BSD-3-Clause.\n", encoding="utf-8",
    )
    result = license_discovery.discover_licenses(root, inputs, hdl)
    assert result["main_license"] is None
    assert result["other_licenses"] == []
    assert result["license_evidence"]["readme_sections"]["entries"] == []

    (root / "README.md").write_text("## License\nConsult the authors.\n", encoding="utf-8")
    result = license_discovery.discover_licenses(root, inputs, hdl)
    assert result["main_license"] is None
    assert result["license_evidence"]["readme_sections"]["entries"] == [
        {"path": "README.md", "scope": "repository", "method": "licensing_section",
         "section": "license", "status": "unresolved"},
    ]


def test_readme_ancestor_scope_and_document_precedence(tmp_path, monkeypatch):
    root, inputs, hdl = _fixture(tmp_path)
    (root / "README.md").write_text("## License\nMIT License\n", encoding="utf-8")
    (root / "rtl" / "README.md").write_text(
        "## License\nLicense: Apache-2.0\n", encoding="utf-8",
    )
    result = license_discovery.discover_licenses(root, inputs, hdl)
    assert result["main_license"] == "Apache-2.0"
    assert result["license_evidence"]["scope"] == "processor"
    assert result["other_licenses"] == ["MIT"]
    (root / "rtl" / "README.txt").write_text("License: BSD-3-Clause\n", encoding="utf-8")
    result = license_discovery.discover_licenses(root, inputs, hdl)
    assert result["main_license"] is None
    assert result["license_status"] == "ambiguous"
    assert result["other_licenses"] == ["Apache-2.0", "BSD-3-Clause", "MIT"]
    (root / "LICENSE").write_text("license text", encoding="utf-8")
    monkeypatch.setattr(license_discovery, "_document_ids", lambda _: ["BSD-3-Clause"])
    result = license_discovery.discover_licenses(root, inputs, hdl)
    assert result["main_license"] == "BSD-3-Clause"
    assert result["license_evidence"]["method"] == "root_license_document"
    assert result["other_licenses"] == ["Apache-2.0", "MIT"]


@pytest.mark.parametrize(
    "header,documents,readmes,expected_main,expected_status,expected_candidates",
    [
        ("", {"LICENSE": "MIT", "COPYING": "Apache-2.0"}, {}, None,
         "ambiguous", ["Apache-2.0", "MIT"]),
        ("// SPDX-License-Identifier: MIT OR Apache-2.0", {}, {},
         "MIT OR Apache-2.0", "detected", None),
        ("// SPDX-License-Identifier: MIT AND Apache-2.0", {}, {},
         "MIT AND Apache-2.0", "detected", None),
        ("// SPDX-License-Identifier: Apache-2.0 WITH SHL-2.1", {}, {},
         "Apache-2.0 WITH SHL-2.1", "detected", None),
        ("", {}, {"rtl/README.md": "License: MIT\n",
                  "rtl/README.txt": "License: BSD-3-Clause\n"}, None,
         "ambiguous", ["BSD-3-Clause", "MIT"]),
        ("", {}, {}, None, "undetected", None),
    ],
)
def test_license_2c_classification_matrix(
    tmp_path, monkeypatch, header, documents, readmes,
    expected_main, expected_status, expected_candidates,
):
    root, inputs, hdl = _fixture(tmp_path, header=header)
    for name, expression in {**documents, **readmes}.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(expression, encoding="utf-8")
    monkeypatch.setattr(license_discovery, "_document_ids",
                        lambda path: [path.read_text(encoding="utf-8")])
    result = license_discovery.discover_licenses(root, inputs, hdl)
    assert result["main_license"] == expected_main
    assert result["license_status"] == expected_status
    assert result["license_evidence"].get("main_candidates") == expected_candidates
    assert result == license_discovery.discover_licenses(root, inputs, hdl)


def test_license_2c_relevant_document_gaps_and_stronger_main(tmp_path, monkeypatch):
    root, inputs, hdl = _fixture(tmp_path)
    (root / "LICENSE").write_text("MIT")
    (root / "rtl" / "COPYING").write_text("unrecognized")
    monkeypatch.setattr(license_discovery, "_document_ids",
                        lambda path: ["MIT"] if path.name == "LICENSE" else [])
    result = license_discovery.discover_licenses(root, inputs, hdl)
    assert result["main_license"] is None
    assert result["license_status"] == "unrecognized"
    assert result["license_evidence"]["paths"] == ["rtl/COPYING"]
    assert result["license_evidence"]["unrecognized_paths"] == ["rtl/COPYING"]

    (root / "rtl" / "COPYING").write_text("Apache-2.0")
    (root / "rtl" / "NOTICE").write_text("unreadable")
    monkeypatch.setattr(license_discovery, "_document_ids",
                        lambda path: None if path.name == "NOTICE" else [path.read_text()])
    result = license_discovery.discover_licenses(root, inputs, hdl)
    assert result["main_license"] == "Apache-2.0"
    assert result["license_status"] == "inferred"
    assert not result["license_evidence"]["scan_complete"]
    assert result["license_evidence"]["unreadable_paths"] == ["rtl/NOTICE"]

    (root / "rtl" / "cpu.sv").write_text(
        "// SPDX-License-Identifier: BSD-3-Clause\nmodule cpu; endmodule\n")
    result = license_discovery.discover_licenses(root, inputs, hdl)
    assert result["main_license"] == "BSD-3-Clause"
    assert result["license_status"] == "detected"
    assert not result["license_evidence"]["scan_complete"]


def test_license_2c_component_document_conflict_and_unreadable_only(tmp_path, monkeypatch):
    root, inputs, hdl = _fixture(tmp_path)
    (root / "LICENSE").write_text("BSD-3-Clause")
    (root / "rtl" / "LICENSE").write_text("MIT")
    (root / "rtl" / "COPYING").write_text("Apache-2.0")
    monkeypatch.setattr(license_discovery, "_document_ids",
                        lambda path: [path.read_text()])
    result = license_discovery.discover_licenses(root, inputs, hdl)
    assert result["main_license"] is None
    assert result["license_status"] == "ambiguous"
    assert result["license_evidence"]["main_candidates"] == ["Apache-2.0", "MIT"]
    assert result["license_evidence"]["paths"] == ["rtl/COPYING", "rtl/LICENSE"]
    assert result["other_licenses"] == ["Apache-2.0", "BSD-3-Clause", "MIT"]

    monkeypatch.setattr(license_discovery, "_document_ids",
                        lambda path: None if path.parent.name == "rtl" else ["BSD-3-Clause"])
    result = license_discovery.discover_licenses(root, inputs, hdl)
    assert result["main_license"] is None
    assert result["license_status"] == "unrecognized"
    assert result["license_evidence"]["paths"] == ["rtl/COPYING", "rtl/LICENSE"]
    assert not result["license_evidence"]["scan_complete"]


@pytest.mark.parametrize("document_ids", [[], None])
def test_license_2c_root_readme_cannot_bypass_unresolved_component_document(
    tmp_path, monkeypatch, document_ids,
):
    root, inputs, hdl = _fixture(tmp_path)
    (root / "rtl" / "COPYING").write_text("unresolved terms")
    (root / "README.md").write_text("License: MIT\n")
    monkeypatch.setattr(license_discovery, "_document_ids", lambda _: document_ids)

    result = license_discovery.discover_licenses(root, inputs, hdl)
    assert result["main_license"] is None
    assert result["license_status"] == "unrecognized"
    assert result["license_evidence"]["method"] == "unrecognized_scoped_documents"
    assert result["license_evidence"]["paths"] == ["rtl/COPYING"]
    assert result["other_licenses"] == ["MIT"]
    assert result["license_evidence"]["scan_complete"] is (document_ids is not None)

    (root / "rtl" / "README.md").write_text("License: Apache-2.0\n")
    result = license_discovery.discover_licenses(root, inputs, hdl)
    assert result["main_license"] == "Apache-2.0"
    assert result["license_status"] == "inferred"
    assert result["license_evidence"]["paths"] == ["rtl/README.md"]
    assert result["other_licenses"] == ["MIT"]

    (root / "rtl" / "COPYING").unlink()
    (root / "rtl" / "README.md").unlink()
    result = license_discovery.discover_licenses(root, inputs, hdl)
    assert result["main_license"] == "MIT"
    assert result["license_evidence"]["paths"] == ["README.md"]
