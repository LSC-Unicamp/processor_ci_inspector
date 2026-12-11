"""MRiscv's nearer component document keeps both grants verbatim."""

from gzip import decompress
from hashlib import sha256
from pathlib import Path

from src.hdl_discovery import discover_source_hdl
from src.license_discovery import _document_ids, discover_licenses


ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "src/license_local_reference/mriscvcore-license.txt.gz"
IRQ_FIXTURE = ROOT / "tests/fixtures/mriscv-irq.v.gz"
IDENTIFIER = "LicenseRef-MRiscv-Component-Combined-Text"
TOP = "mriscvcore/mriscvcore.v"
IRQ = "mriscvcore/IRQ/IRQ.v"


def _fixture(root):
    body = decompress(REFERENCE.read_bytes())
    assert sha256(body).hexdigest() == "2067f0e0da8ff4f124a9b7709587ccadaae5236ffccb2fb099178cd5c9f38a16"
    document = root / "mriscvcore/LICENSE"
    document.parent.mkdir(parents=True)
    document.write_bytes(body)
    assert _document_ids(document) == [IDENTIFIER]
    irq = decompress(IRQ_FIXTURE.read_bytes())
    assert sha256(irq).hexdigest() == "94971fe6628aa5e8ff6f8ad7894deee35f837ac768f9978ff5cc47ed3007d136"
    irq_file = root / IRQ
    irq_file.parent.mkdir(parents=True)
    irq_file.write_bytes(irq)
    paths = [IRQ, TOP] + [f"mriscvcore/unit_{i}.v" for i in range(7)]
    for name in paths[1:]:
        file = root / name
        file.write_text("module mriscvcore; endmodule\n" if name == TOP else
                        "module dependency; endmodule\n", encoding="utf-8")
    return paths


def _result(root, paths):
    hdl = discover_source_hdl(root, top="mriscvcore", sources=paths,
                              overrides={}, original_sources=None, generated=False)
    result = discover_licenses(root, None, hdl, fallback_sources={"rtl_files": paths})
    return hdl, result


def test_exact_nearer_combined_text_overrides_root_document(tmp_path):
    paths = _fixture(tmp_path)
    (tmp_path / "LICENSE").write_text("Different root terms", encoding="utf-8")
    hdl, result = _result(tmp_path, paths)
    assert hdl["hdl_status"] == "detected"
    assert hdl["hdl_evidence"]["paths"] == [TOP]
    assert result["main_license"] == IDENTIFIER
    assert result["main_license"] != "MIT"
    assert result["license_evidence"]["method"] == "exact_local_license_document"


def test_changed_either_grant_peer_or_top_fails_closed(tmp_path):
    paths = _fixture(tmp_path)
    document = tmp_path / "mriscvcore/LICENSE"
    original = document.read_bytes()
    for old, new in ((b"Permission is hereby granted, free of charge",
                      b"Permission is hereby granted for a fee"),
                     (b"REGENTS SPECIFICALLY DISCLAIMS ANY WARRANTIES",
                      b"REGENTS GUARANTEES ALL WARRANTIES")):
        assert old in original
        document.write_bytes(original.replace(old, new, 1))
        assert _result(tmp_path, paths)[1]["main_license"] is None
    document.write_bytes(original)
    (tmp_path / "mriscvcore/COPYING").write_text("Other component terms", encoding="utf-8")
    assert _result(tmp_path, paths)[1]["main_license"] is None
    (tmp_path / "mriscvcore/COPYING").unlink()
    other = tmp_path / TOP
    other.write_text("module other; endmodule\n", encoding="utf-8")
    assert _result(tmp_path, paths)[1]["main_license"] is None


def test_changed_non_utf8_comment_source_stays_unresolved(tmp_path):
    paths = _fixture(tmp_path)
    irq = tmp_path / IRQ
    irq.write_bytes(irq.read_bytes() + b"\n// changed\n")
    assert _result(tmp_path, paths)[0]["hdl_status"] == "unresolved"
    assert _result(tmp_path, paths)[1]["main_license"] is None
