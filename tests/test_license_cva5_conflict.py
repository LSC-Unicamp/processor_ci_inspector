"""Pinned CVA5 project notice does not silently inherit Apache root text."""

from gzip import decompress
from hashlib import sha256
from pathlib import Path

from src.hdl_discovery import discover_source_hdl
from src.license_discovery import discover_licenses


FIXTURES = Path(__file__).resolve().parent / "fixtures/license_cva5_conflict"
PINS = {
    "LICENSE": "7469dea44c718c4e87b30bbc4cbfceeba0cd287f49af0d0d52dbd9040829b1c8",
    "README.md": "60a98df371efc39645c6d430a07b8fd8e15abda12282f59c493add70f6bddc13",
}


def _job(root):
    for name, digest in PINS.items():
        data = decompress((FIXTURES / (name + ".gz")).read_bytes())
        assert sha256(data).hexdigest() == digest
        (root / name).write_bytes(data)
    top = "core/cva5.sv"
    path = root / top
    path.parent.mkdir(parents=True)
    path.write_text("module cva5; endmodule\n", encoding="utf-8")
    hdl = discover_source_hdl(root, top="cva5", sources=[top], overrides={},
                              original_sources=None, generated=False)
    assert hdl["hdl_evidence"]["paths"] == [top]
    return hdl, {"rtl_files": [top]}


def test_conflicting_project_notice_keeps_main_unresolved(tmp_path):
    hdl, sources = _job(tmp_path)
    result = discover_licenses(tmp_path, None, hdl, fallback_sources=sources)
    assert result["main_license"] is None
    assert result["license_status"] == "ambiguous"
    assert result["license_evidence"]["method"] == "pinned_project_notice_conflict"
    assert result["license_evidence"]["paths"] == ["LICENSE", "README.md"]
    assert result["license_evidence"]["conflicting_project_notice"]["root_document"]["identifier"] == "Apache-2.0"
    assert "Apache-2.0" in result["other_licenses"]


def test_conflict_pin_does_not_apply_to_changed_notice_or_unrelated_top(tmp_path):
    hdl, sources = _job(tmp_path)
    readme = tmp_path / "README.md"
    readme.write_bytes(readme.read_bytes() + b"\nChanged project notice.\n")
    changed = discover_licenses(tmp_path, None, hdl, fallback_sources=sources)
    assert changed["license_evidence"]["method"] != "pinned_project_notice_conflict"
    readme.write_bytes(decompress((FIXTURES / "README.md.gz").read_bytes()))
    hdl["hdl_evidence"]["paths"] = ["core/other.sv"]
    unrelated = discover_licenses(tmp_path, None, hdl, fallback_sources=sources)
    assert unrelated["license_evidence"]["method"] != "pinned_project_notice_conflict"
