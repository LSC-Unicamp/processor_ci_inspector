"""Pinned PicoRV32 ISC document regression found in LICENSE-3B review."""

from pathlib import Path

from src.license_discovery import _document_ids, discover_licenses


_REFERENCE = Path(__file__).resolve().parents[1] / "src/license_text_reference/picorv32-isc.txt"


def test_pinned_picorv32_isc_complete_text(tmp_path):
    text = _REFERENCE.read_text(encoding="utf-8")
    (tmp_path / "COPYING").write_text(text, encoding="utf-8")
    assert _document_ids(tmp_path / "COPYING") == ["ISC"]
    result = discover_licenses(tmp_path, None)
    assert result["main_license"] == "ISC"
    assert result["license_status"] == "inferred"
    assert result["license_evidence"]["paths"] == ["COPYING"]


def test_picorv32_isc_substantive_change_is_unresolved(tmp_path):
    text = _REFERENCE.read_text(encoding="utf-8")
    assert "with or without fee" in text
    changed = text.replace("with or without fee", "for noncommercial use only", 1)
    (tmp_path / "COPYING").write_text(changed, encoding="utf-8")
    assert _document_ids(tmp_path / "COPYING") == []
    result = discover_licenses(tmp_path, None)
    assert result["main_license"] is None
    assert result["license_status"] == "unrecognized"
    assert result["license_evidence"]["unrecognized_paths"] == ["COPYING"]
