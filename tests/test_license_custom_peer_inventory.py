"""Exact custom peer documents enter other evidence without electing a main."""

from gzip import decompress
from hashlib import sha256
from pathlib import Path

import pytest

from src.license_discovery import _document_ids, discover_licenses


CUSTOM = Path(__file__).resolve().parents[1] / "src/license_local_reference"
STANDARD = Path(__file__).resolve().parents[1] / "src/license_text_reference"
CASES = (
    ("rocket-berkeley-terms.txt.gz", "54349a017a8a0876fcc5ef281fc37aedbf5a008158395eaad0f589ade7f019cc",
     "LicenseRef-Rocket-Berkeley-Text", b"Redistribution and use", b"Noncommercial use"),
    ("rocket-jtag-terms.txt.gz", "8d0cdcf66ae00aefe3b2f4d48798bca923651cb1ad297ff007b16cfab122ec00",
     "LicenseRef-Rocket-Jtag-Text", b"Redistribution and use", b"Noncommercial use"),
    ("rift-anti996-draft.txt.gz", "678f1db8ad3b1eaa3bfd78bbaff27c4245aaa7f52e49828821e98f61a56f262e",
     "LicenseRef-Rift-Anti996-Draft-Text", b"for any purpose", b"for noncommercial purposes"),
)


@pytest.mark.parametrize("name,digest,identifier,old,new", CASES)
def test_exact_peer_text_and_changed_term(tmp_path, name, digest, identifier, old, new):
    body = decompress((CUSTOM / name).read_bytes())
    assert sha256(body).hexdigest() == digest
    path = tmp_path / "LICENSE"
    path.write_bytes(body)
    assert _document_ids(path) == [identifier]
    assert old in body
    path.write_bytes(body.replace(old, new, 1))
    assert _document_ids(path) == []


def test_rocket_peer_documents_remain_ambiguous(tmp_path):
    (tmp_path / "LICENSE.SiFive").write_bytes((STANDARD / "sifive-apache-2.0.txt").read_bytes())
    (tmp_path / "LICENSE.Berkeley").write_bytes(
        decompress((CUSTOM / "rocket-berkeley-terms.txt.gz").read_bytes()))
    (tmp_path / "LICENSE.jtag").write_bytes(
        decompress((CUSTOM / "rocket-jtag-terms.txt.gz").read_bytes()))
    result = discover_licenses(tmp_path, None)
    assert result["main_license"] is None
    assert result["license_status"] == "ambiguous"
    assert result["license_evidence"]["method"] == "conflicting_scoped_documents"
    assert result["other_licenses"] == [
        "Apache-2.0", "LicenseRef-Rocket-Berkeley-Text", "LicenseRef-Rocket-Jtag-Text"]


def test_rift_peer_documents_remain_ambiguous(tmp_path):
    (tmp_path / "LICENSE.Apache").write_bytes((STANDARD / "spdx-Apache-2.0.txt").read_bytes())
    (tmp_path / "LICENSE.NPL").write_bytes(
        decompress((CUSTOM / "rift-anti996-draft.txt.gz").read_bytes()))
    result = discover_licenses(tmp_path, None)
    assert result["main_license"] is None
    assert result["license_status"] == "ambiguous"
    assert result["license_evidence"]["method"] == "conflicting_scoped_documents"
    assert result["other_licenses"] == ["Apache-2.0", "LicenseRef-Rift-Anti996-Draft-Text"]


def test_single_custom_peer_is_not_eligible_for_main(tmp_path):
    (tmp_path / "LICENSE").write_bytes(
        decompress((CUSTOM / "rift-anti996-draft.txt.gz").read_bytes()))
    result = discover_licenses(tmp_path, None)
    assert result["main_license"] is None
    assert result["license_evidence"]["method"] == "unqualified_local_license_document"
