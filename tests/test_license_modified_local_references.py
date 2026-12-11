"""Modified BSD-like terms retain their own exact local identities."""

from gzip import decompress
from hashlib import sha256
from pathlib import Path

import pytest

from src.license_discovery import _document_ids, discover_licenses


REFERENCES = Path(__file__).resolve().parents[1] / "src/license_local_reference"
SODOR = ("LicenseRef-Sodor-Regents-Terms", "sodor-regents-license.txt.gz",
         "60d5d1530a4b0336dd5e968ce06a84b587e3d0b99789892c1f13ab68485acd5f")
BLACK_PARROT = ("LicenseRef-BlackParrot-UW-Terms", "black-parrot-uw-license.txt.gz",
                "b0ace3b667b34d741066fbf836b7ddaaccf0240fe469a986e580163ea014e69b")
FEMTORV = ("LicenseRef-FemtoRV-Component-Text", "femtorv-component-license.md.gz",
           "4caeba424dffe90d86ffa92e9c232a82143181f304f2b48281ea2ff544fea9f7")
ULTRAEMBEDDED = ("LicenseRef-Ultraembedded-Unfilled-Text",
                 "ultraembedded-unfilled-license.txt.gz",
                 "cfe3e4243d5479542e6ab09128f119585c60aea378f030681ce50f8546c01aa4")


def _document(root, reference):
    identifier, name, digest = reference
    data = decompress((REFERENCES / name).read_bytes())
    assert sha256(data).hexdigest() == digest
    path = root / "LICENSE"
    path.write_bytes(data)
    assert _document_ids(path) == [identifier]
    return path


def _sodor(tmp_path, count):
    document = _document(tmp_path, SODOR)
    paths = [f"src/common/Unit{i:02d}.scala" for i in range(count)]
    for name in paths:
        file = tmp_path / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("package sodor\nclass Unit\n", encoding="utf-8")
    hdl = {"main_hdl": "Scala (Chisel)", "hdl_status": "detected",
           "hdl_evidence": {"method": "original_source_framework",
                            "source_role": "authored_original", "top": "Core", "paths": paths[:8]}}
    sources = {"source_files": paths, "rtl_files": ["Top.v"]}
    return document, hdl, sources


def _black_parrot(tmp_path):
    document = _document(tmp_path, BLACK_PARROT)
    top = "bp_top/src/v/bp_unicore.sv"
    source = tmp_path / top
    source.parent.mkdir(parents=True)
    source.write_text("module bp_unicore; endmodule\n", encoding="utf-8")
    hdl = {"hdl_status": "detected", "hdl_evidence": {
        "method": "top_declaration", "paths": [top]}}
    sources = {"rtl_files": [top]}
    return document, hdl, sources, top


@pytest.mark.parametrize("count", [17, 18, 20])
def test_sodor_local_reference_is_scoped_to_authored_generator(count, tmp_path):
    _, hdl, sources = _sodor(tmp_path, count)
    result = discover_licenses(tmp_path, None, hdl, fallback_sources=sources)
    assert result["main_license"] == SODOR[0]
    assert result["license_status"] == "inferred"
    assert result["license_evidence"]["method"] == "exact_local_license_document"
    assert result["main_license"] != "BSD-3-Clause"


def test_black_parrot_exact_local_reference_and_wrong_top(tmp_path):
    _, hdl, sources, top = _black_parrot(tmp_path)
    result = discover_licenses(tmp_path, None, hdl, fallback_sources=sources)
    assert result["main_license"] == BLACK_PARROT[0]
    assert result["license_status"] == "inferred"
    assert result["main_license"] != "BSD-3-Clause"
    hdl["hdl_evidence"]["paths"] = ["bp_top/src/v/another_top.sv"]
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] is None
    assert (tmp_path / top).exists()


@pytest.mark.parametrize("which,clause,replacement", [
    ("sodor", "REGENTS SPECIFICALLY DISCLAIMS ANY WARRANTIES", "REGENTS GUARANTEES WARRANTIES"),
    ("black-parrot", "IN NO EVENT SHALL UNIVERSITY OF WASHINGTON BE LIABLE",
     "UNIVERSITY OF WASHINGTON SHALL BE LIABLE"),
])
def test_changed_liability_or_disclaimer_fails_closed(which, clause, replacement, tmp_path):
    if which == "sodor":
        document, hdl, sources = _sodor(tmp_path, 17)
    else:
        document, hdl, sources, _ = _black_parrot(tmp_path)
    text = document.read_text(encoding="utf-8")
    assert clause in text
    document.write_text(text.replace(clause, replacement, 1), encoding="utf-8")
    assert _document_ids(document) == []
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] is None


def test_sodor_peer_and_nearer_document_block_root_terms(tmp_path):
    _, hdl, sources = _sodor(tmp_path, 17)
    (tmp_path / "COPYING").write_text("Other processor terms", encoding="utf-8")
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] is None
    (tmp_path / "COPYING").unlink()
    (tmp_path / "src/common/LICENSE").write_text("Different component terms", encoding="utf-8")
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] is None


def _femtorv(tmp_path, kind="electron"):
    identifier, name, digest = FEMTORV
    data = decompress((REFERENCES / name).read_bytes())
    assert sha256(data).hexdigest() == digest
    document = tmp_path / "FemtoRV/LICENSE.md"
    document.parent.mkdir(parents=True)
    document.write_bytes(data)
    assert _document_ids(document) == [identifier]
    top = f"FemtoRV/RTL/PROCESSOR/femtorv32_{kind}.v"
    source = tmp_path / top
    source.parent.mkdir(parents=True)
    source.write_text("module FemtoRV32; endmodule\n", encoding="utf-8")
    hdl = {"main_hdl": "Verilog", "hdl_status": "detected",
           "hdl_evidence": {"method": "top_declaration", "paths": [top],
                            "source_role": "simulation_direct_rtl"}}
    return document, hdl, {"rtl_files": [top]}, top


@pytest.mark.parametrize("kind", ["electron", "gracilis", "petitbateau", "quark"])
def test_femtorv_nearer_exact_component_text(kind, tmp_path):
    _, hdl, sources, _ = _femtorv(tmp_path, kind)
    result = discover_licenses(tmp_path, None, hdl, fallback_sources=sources)
    assert result["main_license"] == FEMTORV[0]
    assert result["license_status"] == "inferred"
    assert result["main_license"] != "BSD-3-Clause"


def test_femtorv_changed_term_peer_document_and_wrong_top_fail_closed(tmp_path):
    document, hdl, sources, top = _femtorv(tmp_path)
    original = document.read_bytes()
    document.write_bytes(original.replace(b"<COPYRIGHT\nHOLDER> BE LIABLE",
                                          b"<COPYRIGHT\nHOLDER> NOT LIABLE", 1))
    assert document.read_bytes() != original
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] is None
    document.write_bytes(original)
    (tmp_path / "FemtoRV/COPYING").write_text("Other component terms", encoding="utf-8")
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] is None
    (tmp_path / "FemtoRV/COPYING").unlink()
    hdl["hdl_evidence"]["paths"] = ["FemtoRV/RTL/PROCESSOR/different.v"]
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] is None
    assert (tmp_path / top).exists()


def _ultraembedded(tmp_path):
    document = _document(tmp_path, ULTRAEMBEDDED)
    top = "core/riscv/riscv_core.v"
    paths = [top] + [f"core/riscv/dependency_{index}.v" for index in range(15)]
    for path in paths:
        source = tmp_path / path
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_text("module riscv_core; endmodule\n" if path == top
                          else "module dependency; endmodule\n", encoding="utf-8")
    hdl = {"main_hdl": "Verilog", "hdl_status": "detected",
           "hdl_evidence": {"method": "top_declaration", "paths": [top],
                            "source_role": "simulation_direct_rtl"}}
    return document, hdl, {"rtl_files": paths}


def test_unfilled_project_text_has_exact_local_identity(tmp_path):
    document, hdl, sources = _ultraembedded(tmp_path)
    result = discover_licenses(tmp_path, None, hdl, fallback_sources=sources)
    assert result["main_license"] == ULTRAEMBEDDED[0]
    assert result["main_license"] != "BSD-3-Clause"
    original = document.read_bytes()
    assert b"{organization}" in original
    document.write_bytes(original.replace(b"{organization}", b"the author"))
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] is None


def test_unfilled_project_text_requires_exact_selected_job(tmp_path):
    _, hdl, sources = _ultraembedded(tmp_path)
    sources["rtl_files"][-1] = "outside/another.v"
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] is None
    sources["rtl_files"][-1] = "core/riscv/dependency_14.v"
    hdl["hdl_evidence"]["paths"] = ["core/riscv/dependency_00.v"]
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] is None
