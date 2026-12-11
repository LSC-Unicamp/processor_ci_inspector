"""The Minerva project text has its own exact identity and scope."""

from gzip import decompress
from hashlib import sha256
from pathlib import Path

from src.license_discovery import discover_licenses


REFERENCES = Path(__file__).resolve().parents[1] / "src/license_local_reference"
IDENTIFIER = "LicenseRef-Minerva-Project-Text"


def _fixture(root):
    body = decompress((REFERENCES / "minerva-license.txt.gz").read_bytes())
    readme = decompress((REFERENCES / "minerva-readme.md.gz").read_bytes())
    assert sha256(body).hexdigest() == "1228141371f2695eaa231af17002f5ca9a310b6b46a2bbf18684523d352d2e28"
    assert sha256(readme).hexdigest() == "3f5cdf12d83ef57bcd0dbaada559bce102c21e2b62279862b75c913bdd022235"
    (root / "LICENSE.txt").write_bytes(body)
    (root / "README.md").write_bytes(readme)
    originals = [f"minerva/unit_{i:02d}.py" for i in range(23)]
    for name in originals:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("from amaranth import Module\n", encoding="utf-8")
    hdl = {"main_hdl": "Python (Amaranth)", "hdl_status": "detected",
           "generated_rtl": True,
           "hdl_evidence": {"top": "minerva_cpu", "method": "original_source_framework",
                            "source_role": "authored_original", "paths": originals[:8]}}
    sources = {"source_files": originals, "rtl_files": ["minerva_cpu.v"]}
    return hdl, sources


def test_exact_minerva_document_is_local_text_not_standard_bsd(tmp_path):
    hdl, sources = _fixture(tmp_path)
    result = discover_licenses(tmp_path, None, hdl, fallback_sources=sources)
    assert result["main_license"] == IDENTIFIER
    assert result["license_evidence"]["method"] == "exact_local_license_document"
    assert result["main_license"] != "BSD-2-Clause"


def test_changed_terms_readme_scope_or_peer_fail_closed(tmp_path):
    hdl, sources = _fixture(tmp_path)
    license_file = tmp_path / "LICENSE.txt"
    original = license_file.read_bytes()
    assert b"strongly\nencouraged" in original
    license_file.write_bytes(original.replace(b"strongly\nencouraged", b"required", 1))
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] is None
    license_file.write_bytes(original)
    readme = tmp_path / "README.md"
    original_readme = readme.read_bytes()
    readme.write_bytes(original_readme + b"\nDifferent processor license.\n")
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] is None
    readme.write_bytes(original_readme)
    hdl["hdl_evidence"]["top"] = "other_cpu"
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] is None
    hdl["hdl_evidence"]["top"] = "minerva_cpu"
    (tmp_path / "COPYING").write_text("Other processor terms", encoding="utf-8")
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] is None
