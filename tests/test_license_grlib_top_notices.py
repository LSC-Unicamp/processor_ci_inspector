"""Pinned GRLIB comment decoding and processor-top GPL elections."""

from gzip import decompress
from hashlib import sha256
from pathlib import Path

import pytest

from src.hdl_discovery import discover_source_hdl
from src.license_discovery import discover_licenses
from src.license_headers import read_pinned_top_notice


FIXTURES = Path(__file__).resolve().parent / "fixtures/grlib_license_tops"
CASES = (
    ("NOEL-V", "noel-charrom.vhd.gz",
     "7f531012f5bc58215ba1c896b70add03defa93c30e9daca1070e9997789195b5",
     "lib/gaisler/noelv/subsys/noelvcpu.vhd", "noelvcpu.vhd.gz",
     "78e78ad93528e1eafe0cb377a2c83d576e19e0f0cd01a6ea0a307fc98e589265",
     "noelvcpu"),
    ("ReonV", "reon-charrom.vhd.gz",
     "86deb2f3ede3cf0e3fa19b317c9857794a92c1f4bae6ce15d7bed1607a67ef55",
     "lib/gaisler/leon3v3/leon3x.vhd", "leon3x.vhd.gz",
     "92a2733214d6d9a7891809ffc443ce748dcd0021d5017f240c0c17fbc277f987",
     "leon3x"),
)


def _fixture(root, case):
    _, comment_name, comment_hash, top_path, top_name, top_hash, top = case
    comment_path = "lib/gaisler/misc/charrom.vhd"
    for path, name, digest in ((comment_path, comment_name, comment_hash),
                               (top_path, top_name, top_hash)):
        body = decompress((FIXTURES / name).read_bytes())
        assert sha256(body).hexdigest() == digest
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(body)
    return [comment_path, top_path], top


def _result(root, sources, top):
    hdl = discover_source_hdl(root, top=top, sources=sources, overrides={},
                              original_sources=None, generated=False)
    license_result = discover_licenses(root, None, hdl,
                                        fallback_sources={"rtl_files": sources})
    return hdl, license_result


@pytest.mark.parametrize("case", CASES, ids=[entry[0] for entry in CASES])
def test_exact_comment_decode_reaches_unique_gpl2_or_later_top(case, tmp_path):
    sources, top = _fixture(tmp_path, case)
    hdl, result = _result(tmp_path, sources, top)
    assert hdl["main_hdl"] == "VHDL"
    assert hdl["hdl_evidence"]["paths"] == [sources[1]]
    assert read_pinned_top_notice(tmp_path, sources[1]) == "GPL-2.0-or-later"
    assert result["main_license"] == "GPL-2.0-or-later"
    assert result["license_status"] == "detected"
    assert result["license_evidence"]["method"] == "top_source_complete_notice"


@pytest.mark.parametrize("case", CASES, ids=[entry[0] for entry in CASES])
def test_changed_notice_comment_bytes_and_duplicate_top_fail_closed(case, tmp_path):
    sources, top = _fixture(tmp_path, case)
    top_file = tmp_path / sources[1]
    original = top_file.read_bytes()
    assert b"either version 2 of the License, or" in original
    top_file.write_bytes(original.replace(b"either version 2 of the License, or",
                                          b"only version 2 of the License", 1))
    assert _result(tmp_path, sources, top)[1]["main_license"] is None
    top_file.write_bytes(original)

    comment_file = tmp_path / sources[0]
    original_comment = comment_file.read_bytes()
    comment_file.write_bytes(original_comment + b"\n-- changed copy\n")
    assert _result(tmp_path, sources, top)[0]["hdl_status"] == "unresolved"
    comment_file.write_bytes(original_comment)

    duplicate = tmp_path / "duplicate.vhd"
    duplicate.write_text(f"entity {top} is end;\n", encoding="utf-8")
    duplicate_hdl = _result(tmp_path, sources + ["duplicate.vhd"], top)[0]
    assert duplicate_hdl["hdl_status"] == "unresolved"
    assert duplicate_hdl["hdl_evidence"]["reason"] == "top_ambiguous"
    assert _result(tmp_path, sources + ["duplicate.vhd"], top)[1]["main_license"] is None
