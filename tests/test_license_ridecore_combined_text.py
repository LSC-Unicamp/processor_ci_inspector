"""Ridecore's two grant/disclaimer blocks retain one exact local text ID."""

from gzip import decompress
from hashlib import sha256
from pathlib import Path

from src.license_discovery import _document_ids, discover_licenses


REFERENCE = Path(__file__).resolve().parents[1] / "src/license_local_reference/ridecore-license.txt.gz"
IDENTIFIER = "LicenseRef-Ridecore-Combined-Text"
TOP = "src/fpga/pipeline.v"


def _fixture(root):
    body = decompress(REFERENCE.read_bytes())
    assert sha256(body).hexdigest() == "dc46ff253f0314ab6159675814356a350c6dba4fd96da2793bd0df661e9f4fa3"
    license_file = root / "LICENSE"
    license_file.write_bytes(body)
    assert _document_ids(license_file) == [IDENTIFIER]
    paths = [TOP] + [f"src/fpga/unit_{i:02d}.v" for i in range(38)]
    for name in paths:
        file = root / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("module pipeline; endmodule\n" if name == TOP else
                        "module dependency; endmodule\n", encoding="utf-8")
    hdl = {"main_hdl": "Verilog", "hdl_status": "detected",
           "hdl_evidence": {"method": "top_declaration", "paths": [TOP],
                            "source_role": "simulation_direct_rtl"}}
    return hdl, {"rtl_files": paths}


def test_exact_combined_document_is_not_standard_bsd(tmp_path):
    hdl, sources = _fixture(tmp_path)
    result = discover_licenses(tmp_path, None, hdl, fallback_sources=sources)
    assert result["main_license"] == IDENTIFIER
    assert result["main_license"] != "BSD-3-Clause"
    assert result["license_evidence"]["method"] == "exact_local_license_document"


def test_changed_either_block_peer_or_scope_fails_closed(tmp_path):
    hdl, sources = _fixture(tmp_path)
    file = tmp_path / "LICENSE"
    original = file.read_bytes()
    for old, new in ((b"The name of the author may not be used", b"The name of the author may be used"),
                     (b"REGENTS SPECIFICALLY DISCLAIMS ANY WARRANTIES",
                      b"REGENTS GUARANTEES ALL WARRANTIES")):
        assert old in original
        file.write_bytes(original.replace(old, new, 1))
        assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] is None
    file.write_bytes(original)
    (tmp_path / "COPYING").write_text("Additional terms", encoding="utf-8")
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] is None
    (tmp_path / "COPYING").unlink()
    hdl["hdl_evidence"]["paths"] = ["src/fpga/other.v"]
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] is None
    hdl["hdl_evidence"]["paths"] = [TOP]
    sources["rtl_files"] = sources["rtl_files"][:-1]
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] is None
