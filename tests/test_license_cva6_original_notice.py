"""The pinned CVA6 processor notice outranks peer repository documents."""

import gzip
import hashlib
import json
import tarfile
from io import BytesIO
from pathlib import Path

from src.license_discovery import discover_licenses
from src.license_headers import read_pinned_top_notice


SNAPSHOT = Path(__file__).parent / "fixtures/license_cva6_snapshot.tar.gz"
SNAPSHOT_SHA = "89196b9f97a5a230c9703a58745a8029ca269eab47d4fb091d8edbe5579164f4"
REVISION = "c62515de1a624d0c10a8bf4592028464dfe76b83"


def _case(tmp_path):
    compressed = SNAPSHOT.read_bytes()
    assert hashlib.sha256(compressed).hexdigest() == SNAPSHOT_SHA
    with tarfile.open(fileobj=BytesIO(gzip.decompress(compressed))) as archive:
        for entry in archive.getmembers():
            assert entry.isfile() and not Path(entry.name).is_absolute()
            assert ".." not in Path(entry.name).parts
            destination = tmp_path / entry.name
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(archive.extractfile(entry).read())
    config = json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))
    sources = {"source_files": config["source_files"], "rtl_files": config["sim_files"],
               "source_revision": REVISION}
    hdl = {"hdl_status": "unresolved", "generated_rtl": True,
           "hdl_evidence": {"top": "cva6_processorci", "paths": [],
                            "reason": "original_framework_unrecognized"}}
    return sources, hdl


def test_pinned_original_processor_notice_selects_shl_with_peer_documents(tmp_path):
    sources, hdl = _case(tmp_path)
    assert read_pinned_top_notice(tmp_path, "core/cva6.sv") == "SHL-0.51"
    result = discover_licenses(tmp_path, None, hdl, fallback_sources=sources)
    assert result["main_license"] == "SHL-0.51"
    assert result["license_status"] == "inferred"
    evidence = result["license_evidence"]
    assert evidence["method"] == "pinned_original_processor_notice"
    assert evidence["paths"] == ["core/cva6.sv"]
    assert evidence["scope"] == "processor"
    assert evidence["original_processor_notice"]["source_sha256"] == (
        "29dc885c1291aab2ac11c2437957010266ed49b27a5f4f45fc1f8440c36be2b9")


def test_changed_processor_terms_and_peer_document_fail_closed(tmp_path):
    sources, hdl = _case(tmp_path)
    original = (tmp_path / "core/cva6.sv").read_bytes()
    assert b"you may not use this file" in original
    (tmp_path / "core/cva6.sv").write_bytes(
        original.replace(b"you may not use this file", b"you may use this file", 1))
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] is None
    (tmp_path / "core/cva6.sv").write_bytes(original)
    peer = tmp_path / "LICENSE.Berkeley"
    peer.write_bytes(peer.read_bytes() + b"\nAdditional terms.\n")
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] is None


def test_changed_source_profile_or_generated_top_fails_closed(tmp_path):
    sources, hdl = _case(tmp_path)
    sources["source_files"] = sources["source_files"][:-1]
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] is None
    sources, hdl = _case(tmp_path)
    sources["source_revision"] = "different"
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] is None
    sources["source_revision"] = REVISION
    hdl["hdl_evidence"]["top"] = "different"
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] is None
