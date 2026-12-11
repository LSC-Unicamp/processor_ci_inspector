"""The exact E603 project restriction is evidence, without a main license ID."""

import gzip
import hashlib
import tarfile
from io import BytesIO
from pathlib import Path

from src.license_discovery import discover_licenses


SNAPSHOT = Path(__file__).parent / "fixtures/license_e603_snapshot.tar.gz"
SNAPSHOT_SHA = "33747593cb8a25eab411472805ecf2cb7dbe496f7082a979722dd6aa6456b11a"
SOURCES = (
    "design/core/e603_core_rams.v", "design/tech/e603_hand_mux_bit.v",
    "design/soc/e603_soc_misc.v",
)


def _case(root):
    compressed = SNAPSHOT.read_bytes()
    assert hashlib.sha256(compressed).hexdigest() == SNAPSHOT_SHA
    with tarfile.open(fileobj=BytesIO(gzip.decompress(compressed))) as archive:
        for entry in archive.getmembers():
            assert entry.isfile() and not Path(entry.name).is_absolute()
            assert ".." not in Path(entry.name).parts
            path = root / entry.name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(archive.extractfile(entry).read())
    sources = {"rtl_files": list(SOURCES),
               "source_revision": "b246aaa5343b195c0e73ab0776871a3a60b29e0d"}
    hdl = {"hdl_status": "detected", "generated_rtl": False,
           "hdl_evidence": {"method": "top_declaration", "top": "e603_core_rams",
                            "paths": [SOURCES[0]]}}
    return sources, hdl


def test_exact_restriction_is_visible_but_main_unresolved(tmp_path):
    sources, hdl = _case(tmp_path)
    result = discover_licenses(tmp_path, None, hdl, fallback_sources=sources)
    assert result["main_license"] is None
    assert result["license_status"] == "unrecognized"
    evidence = result["license_evidence"]
    assert evidence["method"] == "pinned_restricted_readme_notice"
    assert evidence["paths"] == ["README.md"]
    assert evidence["scope"] == "processor"
    assert evidence["project_restriction"] == {
        "path": "README.md",
        "sha256": "40795070b322062dd83184d23fd67457de8d2d19b849d259144ab9417897f5b7",
        "notice": "academic_or_educational_use_only; commercial_license_required",
        "complete_processor_terms": "unavailable",
    }


def test_changed_restriction_or_top_does_not_inherit_pin(tmp_path):
    sources, hdl = _case(tmp_path)
    readme = tmp_path / "README.md"
    original = readme.read_bytes()
    assert b"ONLY" in original
    readme.write_bytes(original.replace(b"ONLY", b"MAYBE", 1))
    changed = discover_licenses(tmp_path, None, hdl, fallback_sources=sources)
    assert changed["license_evidence"]["method"] != "pinned_restricted_readme_notice"
    readme.write_bytes(original)
    hdl["hdl_evidence"]["paths"] = ["design/core/other.v"]
    unrelated = discover_licenses(tmp_path, None, hdl, fallback_sources=sources)
    assert unrelated["license_evidence"]["method"] != "pinned_restricted_readme_notice"


def test_changed_source_profile_or_revision_does_not_inherit_pin(tmp_path):
    sources, hdl = _case(tmp_path)
    sources["rtl_files"] = sources["rtl_files"][:-1]
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)[
        "license_evidence"]["method"] != "pinned_restricted_readme_notice"
    sources["rtl_files"] = list(SOURCES)
    sources["source_revision"] = "different"
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)[
        "license_evidence"]["method"] != "pinned_restricted_readme_notice"
