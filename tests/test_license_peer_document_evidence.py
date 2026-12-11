"""Exact standard peer documents improve inventory without choosing a main."""

from hashlib import sha256
from pathlib import Path

import pytest

from src.license_discovery import _document_ids, discover_licenses


REFERENCES = Path(__file__).resolve().parents[1] / "src/license_text_reference"
CASES = (
    ("boom-bsd-3-clause.txt", "0dff9c3cc0950c7ae66a0d88eec0cee96a978d0bb3525a9cddc309fcd860b004",
     "BSD-3-Clause", b"with or without\nmodification", b"only without\nmodification"),
    ("sifive-apache-2.0.txt", "63b453c2c3f5e5d31007f55eaacc2b72e8b7a40e6ab33eae6972ba010fa7acc4",
     "Apache-2.0", b"royalty-free", b"noncommercial"),
)


@pytest.mark.parametrize("name,digest,identifier,old,new", CASES)
def test_exact_document_and_substantive_mutation(tmp_path, name, digest, identifier, old, new):
    body = (REFERENCES / name).read_bytes()
    assert sha256(body).hexdigest() == digest
    path = tmp_path / "LICENSE"
    path.write_bytes(body)
    assert _document_ids(path) == [identifier]
    assert old in body
    path.write_bytes(body.replace(old, new, 1))
    assert _document_ids(path) == []


def test_two_known_peer_documents_still_have_no_main(tmp_path):
    (tmp_path / "LICENSE").write_bytes((REFERENCES / "boom-bsd-3-clause.txt").read_bytes())
    (tmp_path / "LICENSE.SiFive").write_bytes((REFERENCES / "sifive-apache-2.0.txt").read_bytes())
    result = discover_licenses(tmp_path, None)
    assert result["main_license"] is None
    assert result["license_status"] == "ambiguous"
    assert result["license_evidence"]["method"] == "conflicting_scoped_documents"
    assert result["other_licenses"] == ["Apache-2.0", "BSD-3-Clause"]


def test_unrecognized_third_peer_still_blocks_main(tmp_path):
    (tmp_path / "LICENSE.SiFive").write_bytes((REFERENCES / "sifive-apache-2.0.txt").read_bytes())
    (tmp_path / "LICENSE.Berkeley").write_text("Distinct Regents terms\n", encoding="utf-8")
    result = discover_licenses(tmp_path, None)
    assert result["main_license"] is None
    assert result["license_status"] == "ambiguous"
    assert result["license_evidence"]["method"] == "incomplete_scoped_documents"
    assert result["other_licenses"] == ["Apache-2.0"]
