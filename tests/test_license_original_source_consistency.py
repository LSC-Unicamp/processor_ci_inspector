"""Generator-source MIT evidence with an unavailable generated RTL output."""

from src.license_discovery import discover_licenses


ENTRYPOINT = "src/main/scala/naxriscv/Gen.scala"


def _source_set(tmp_path):
    paths = [ENTRYPOINT] + [
        f"src/main/scala/naxriscv/core/Unit{i:03d}.scala" for i in range(123)]
    for index, path in enumerate(paths):
        source = tmp_path / path
        source.parent.mkdir(parents=True, exist_ok=True)
        header = "// SPDX-License-Identifier: MIT\n" if index < 110 else ""
        source.write_text(header + "package naxriscv\nclass Unit {}\n", encoding="utf-8")
    hdl = {"main_hdl": "SpinalHDL", "hdl_status": "detected", "generated_rtl": True,
           "hdl_evidence": {"method": "original_source_framework", "source_role": "authored_original",
                            "top": "NaxRiscv", "paths": [ENTRYPOINT]}}
    sources = {"source_files": paths, "rtl_files": ["NaxRiscv.v"]}
    return paths, hdl, sources


def test_consistent_authored_generator_source_is_inferred(tmp_path):
    _, hdl, sources = _source_set(tmp_path)
    result = discover_licenses(tmp_path, None, hdl, fallback_sources=sources)
    assert result["main_license"] == "MIT"
    assert result["license_status"] == "inferred"
    evidence = result["license_evidence"]
    assert evidence["method"] == "consistent_original_source_spdx"
    assert evidence["paths"] == [ENTRYPOINT]
    assert evidence["original_source_declaration"] == {
        "identifier": "MIT", "entrypoint": ENTRYPOINT,
        "configured_original_count": 124, "matching_declarations": 110,
        "untagged_original_count": 14, "generated_output_declaration": "unavailable",
    }
    assert not evidence["scan_complete"]


def test_conflicting_or_invalid_generator_header_blocks_selection(tmp_path):
    paths, hdl, sources = _source_set(tmp_path)
    other = tmp_path / paths[1]
    other.write_text("// SPDX-License-Identifier: Apache-2.0\npackage naxriscv\n",
                     encoding="utf-8")
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] is None
    other.write_text("// SPDX-License-Identifier: MIT\npackage naxriscv\n", encoding="utf-8")
    generator = tmp_path / ENTRYPOINT
    generator.write_text("// SPDX-License-Identifier: unknown-custom-id\npackage naxriscv\n",
                         encoding="utf-8")
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] is None


def test_missing_or_extra_source_and_peer_document_block_selection(tmp_path):
    paths, hdl, sources = _source_set(tmp_path)
    (tmp_path / paths[2]).unlink()
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] is None
    (tmp_path / paths[2]).write_text("// SPDX-License-Identifier: MIT\npackage naxriscv\n",
                                    encoding="utf-8")
    sources["source_files"] = paths[:-1]
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] is None
    sources["source_files"] = paths
    (tmp_path / "LICENSE").write_text("Different project terms", encoding="utf-8")
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] is None


def test_framework_role_must_be_authored_original(tmp_path):
    _, hdl, sources = _source_set(tmp_path)
    hdl["hdl_evidence"]["source_role"] = "simulation"
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] is None
