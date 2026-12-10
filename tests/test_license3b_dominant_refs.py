"""Complete pinned documents from three LICENSE-3B dominant miss classes."""

from pathlib import Path

import pytest

from src.license_discovery import _document_ids, discover_licenses


_REFERENCES = Path(__file__).resolve().parents[1] / "src/license_text_reference"


@pytest.mark.parametrize("name,identifier,old,new", [
    ("rs5-mit.txt", "MIT", "without restriction", "only for noncommercial use"),
    ("aquila-bsd-3-clause.txt", "BSD-3-Clause",
     "with or without\nmodification", "only for noncommercial use"),
    ("veer-apache-2.0.txt", "Apache-2.0",
     "perpetual, worldwide", "noncommercial, worldwide"),
    ("flute-apache-2.0.txt", "Apache-2.0",
     "royalty-free, irrevocable", "noncommercial, irrevocable"),
    ("femtorv-bsd-3-clause.txt", "BSD-3-Clause",
     "with or without\nmodification", "only for noncommercial use"),
    ("fedar-mit.txt", "MIT", "without restriction", "only for noncommercial use"),
    ("scarv-mit.txt", "MIT", "without restriction", "only for noncommercial use"),
    ("pulpino-shl-0.51.txt", "SHL-0.51",
     "perpetual, worldwide", "noncommercial, worldwide"),
])
def test_complete_pinned_variant_and_substantive_negative(tmp_path, name, identifier, old, new):
    text = (_REFERENCES / name).read_text(encoding="utf-8")
    assert old in text
    document = tmp_path / "LICENSE"
    document.write_text(text, encoding="utf-8")
    assert _document_ids(document) == [identifier]
    positive = discover_licenses(tmp_path, None)
    assert positive["main_license"] == identifier
    assert positive["license_status"] == "inferred"

    document.write_text(text.replace(old, new, 1), encoding="utf-8")
    assert _document_ids(document) == []
    negative = discover_licenses(tmp_path, None)
    assert negative["main_license"] is None
    assert negative["license_status"] == "unrecognized"
    assert negative["license_evidence"]["unrecognized_paths"] == ["LICENSE"]
