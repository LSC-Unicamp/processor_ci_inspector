"""Source-pinned complete notices on uniquely resolved processor tops."""

from hashlib import sha256
from pathlib import Path

import pytest

from src.license_discovery import discover_licenses
from src.license_headers import read_pinned_top_notice


FIXTURES = Path(__file__).resolve().parent / "fixtures/license_source_notices"
CASES = (
    ("openpiton-ariane.txt", "83dc68cc4b98a1460414a24a59b46349051fa8213bb9dff9661e2eb2098d5e5f",
     "rtl/ariane.sv", "SHL-0.51", "you may not use this file", "you may use this file"),
    ("super-riscv.txt", "862f03f7ae3b91ea03674657d4ce3a0f3c5ddaf148173fe413ad3b4b1e7adced",
     "rtl/super_riscv.sv", "GPL-3.0-or-later",
     "(at your option) any later version", "only version 3"),
    ("vroom.txt", "f518364176741b3a39744a9f8c3ee798dc14ef199ef521e50f1ac0e739978db4",
     "rv/chip.sv", "GPL-3.0-or-later",
     "(at your option) any later version", "only version 3"),
)


def _result(tmp_path, body, path, *, top=True):
    source = tmp_path / path
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_bytes(body)
    hdl = ({"hdl_status": "detected", "hdl_evidence": {
        "method": "top_declaration", "paths": [path]}} if top else None)
    return discover_licenses(tmp_path, None, hdl, fallback_sources={"rtl_files": [path]})


@pytest.mark.parametrize("entry", CASES, ids=[entry[0] for entry in CASES])
def test_complete_notice_on_unique_top(entry, tmp_path):
    name, digest, path, identifier, _, _ = entry
    body = (FIXTURES / name).read_bytes()
    assert sha256(body).hexdigest() == digest
    result = _result(tmp_path, body, path)
    assert read_pinned_top_notice(tmp_path, path) == identifier
    assert result["main_license"] == identifier
    assert result["license_status"] == "detected"
    assert result["license_evidence"]["method"] == "top_source_complete_notice"
    assert result["license_evidence"]["paths"] == [path]
    assert _result(tmp_path, body, path, top=False)["main_license"] is None


@pytest.mark.parametrize("entry", CASES, ids=[entry[0] for entry in CASES])
def test_changed_clause_or_added_restriction_does_not_select(entry, tmp_path):
    name, _, path, _, old, new = entry
    body = (FIXTURES / name).read_bytes()
    assert old.encode() in body
    changed = body.replace(old.encode(), new.encode(), 1)
    assert _result(tmp_path, changed, path)["main_license"] is None
    # The extra comment is before the first code token, not after the module.
    marker = (b"module ariane" if name.startswith("open") else
              b"module chip" if name == "vroom.txt" else b"module super_riscv")
    restricted = body.replace(marker, b"// Noncommercial use only.\n" + marker, 1)
    assert _result(tmp_path, restricted, path)["main_license"] is None


@pytest.mark.parametrize("entry", CASES, ids=[entry[0] for entry in CASES])
def test_invalid_or_conflicting_spdx_on_top_blocks_notice(entry, tmp_path):
    name, _, path, _, _, _ = entry
    body = (FIXTURES / name).read_bytes()
    source = tmp_path / path
    invalid = b"// SPDX-License-Identifier: invalid-example\n" + body
    result = _result(tmp_path, invalid, path)
    assert result["main_license"] is None
    assert result["license_status"] == "ambiguous"
    assert source.exists()


def test_gpl_body_without_top_election_does_not_select(tmp_path):
    reference = Path(__file__).resolve().parents[1] / "src/license_notice_reference/dv-gpl-v3-body.txt"
    (tmp_path / "LICENSE").write_bytes(reference.read_bytes())
    assert discover_licenses(tmp_path, None)["main_license"] is None
