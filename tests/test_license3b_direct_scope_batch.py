"""Pinned complete root documents behind direct processor README notices."""

import hashlib
import json
from pathlib import Path

import pytest

from src.hdl_discovery import discover_direct_hdl
from src.license_discovery import _document_ids, discover_licenses
from src.neutral_input import load_inspector_inputs


REFERENCES = Path(__file__).resolve().parents[1] / "src/license_text_reference"


@pytest.mark.parametrize("name,digest,identifier,old,new", [
    ("apache-riscv-pipeline-core.txt", "949f5e221071c9efc8fdfb038443ca4c0d816534413068cf215ee4192235a9d1",
     "Apache-2.0", "royalty-free", "noncommercial"),
    ("apache-taiga.txt", "7469dea44c718c4e87b30bbc4cbfceeba0cd287f49af0d0d52dbd9040829b1c8",
     "Apache-2.0", "royalty-free", "noncommercial"),
    ("mit-drim-s.txt", "7fc89bf6973da9820465e7ccc70e526fba370c9b4c539f7e60cba195e3b19698",
     "MIT", "without restriction", "only for noncommercial use"),
    ("mit-friscv.txt", "195464f3263b03a13c46458925dcbe7edd014120056cea88504b7a1f7d3643fc",
     "MIT", "without restriction", "only for noncommercial use"),
    ("mit-riscv-atom.txt", "4dee0cf6f23eb759576be59dff62d1acbb213a9c96407bc73549862e3c55db01",
     "MIT", "without restriction", "only for noncommercial use"),
    ("mit-riscv32-cpu-chisel.txt", "03a26b06d224380a02bf100e05fff3b2dfc71b14d4e2fa685ec9963a87563c22",
     "MIT", "without restriction", "only for noncommercial use"),
])
def test_complete_notice_document_and_modified_terms(tmp_path, name, digest, identifier, old, new):
    body = (REFERENCES / name).read_bytes()
    assert hashlib.sha256(body).hexdigest() == digest
    document = tmp_path / "LICENSE"
    document.write_bytes(body)
    assert _document_ids(document) == [identifier]
    assert discover_licenses(tmp_path, None)["main_license"] == identifier

    text = body.decode("utf-8")
    assert old in text
    document.write_text(text.replace(old, new), encoding="utf-8")
    assert _document_ids(document) == []
    assert discover_licenses(tmp_path, None)["main_license"] is None


def _configured_processor(tmp_path, *, header=""):
    root = tmp_path / "checkout"
    (root / "rtl").mkdir(parents=True)
    (root / "rtl/cpu.sv").write_text(header + "\nmodule cpu; endmodule\n", encoding="utf-8")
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


def test_closer_component_terms_block_root_document_and_readme(tmp_path):
    root, inputs, hdl = _configured_processor(tmp_path)
    (root / "LICENSE").write_bytes((REFERENCES / "mit-drim-s.txt").read_bytes())
    (root / "README.md").write_text("Project license: MIT.\n", encoding="utf-8")
    (root / "rtl/LICENSE").write_text("Additional component terms for this processor.\n",
                                      encoding="utf-8")
    result = discover_licenses(root, inputs, hdl)
    assert result["main_license"] is None
    assert result["license_evidence"]["method"] == "unrecognized_scoped_documents"
    assert "MIT" in result["other_licenses"]


def test_explicit_top_declaration_precedes_root_document(tmp_path):
    root, inputs, hdl = _configured_processor(
        tmp_path, header="// SPDX-License-Identifier: Apache-2.0")
    (root / "LICENSE").write_bytes((REFERENCES / "mit-drim-s.txt").read_bytes())
    result = discover_licenses(root, inputs, hdl)
    assert result["main_license"] == "Apache-2.0"
    assert result["license_status"] == "detected"
    assert "MIT" in result["other_licenses"]
