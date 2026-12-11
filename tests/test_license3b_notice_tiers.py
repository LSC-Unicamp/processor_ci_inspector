"""Finite source-notice cases from the reviewed LICENSE-3B differences."""

from hashlib import sha256
from pathlib import Path

import pytest

from src.license_discovery import discover_licenses
from src.license_headers import read_apache_notice


REFERENCES = Path(__file__).resolve().parents[1] / "src/license_notice_reference"
APACHE = """// Copyright 2024 Example Authors
// Licensed under the Apache License, Version 2.0 (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
// http://www.apache.org/licenses/LICENSE-2.0
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.
module top; endmodule
"""
HDL = {"hdl_status": "detected", "hdl_evidence": {
    "method": "top_declaration", "paths": ["rtl/top.v"]}}


def _top(tmp_path, body=APACHE, *, hdl=HDL):
    (tmp_path / "rtl").mkdir(exist_ok=True)
    (tmp_path / "rtl/top.v").write_text(body, encoding="utf-8")
    return discover_licenses(tmp_path, None, hdl,
                             fallback_sources={"rtl_files": ["rtl/top.v"]})


def test_complete_selected_apache_source_notice(tmp_path):
    result = _top(tmp_path)
    assert result["main_license"] == "Apache-2.0"
    assert result["license_status"] == "detected"
    assert result["license_evidence"]["method"] == "top_source_apache_notice"


@pytest.mark.parametrize("body", [
    APACHE.replace("you may not use", "you may use"),
    APACHE.replace("WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND", "WITH WARRANTIES"),
    APACHE.replace("limitations under the License.", "limitations under the License.\n// Noncommercial use only."),
    APACHE.replace("// limitations under the License.\n", ""),
    "// header filler\n" * 101 + APACHE,
])
def test_incomplete_or_changed_apache_notice_is_unresolved(tmp_path, body):
    assert _top(tmp_path, body)["main_license"] is None


def test_apache_notice_needs_selected_top_and_no_conflicting_tag(tmp_path):
    assert _top(tmp_path, hdl=None)["main_license"] is None
    invalid = APACHE.replace("// Copyright", "// SPDX-License-Identifier: not-a-license\n// Copyright")
    result = _top(tmp_path, invalid)
    assert result["main_license"] is None
    assert result["license_status"] == "ambiguous"


@pytest.mark.parametrize("name,digest", [
    ("fede-gpl3-later.txt", "2294df7aba11688eb7dc78d89f0991c3a936344bd5080877a21f2b9753d45036"),
    ("dv-cpu-rv-gpl3-later-readme.md", "efde88e16d5c1ac4c598fa6cf2810afea73049076810a1bfa5832fabdbfa78b1"),
    ("dv-gpl-v3-body.txt", "3972dc9744f6499f0f9b2dbf76696f2ae7ad8af9b23dde66d6af86c9dfb36986"),
])
def test_notice_references_are_exact_pinned_bytes(name, digest):
    assert sha256((REFERENCES / name).read_bytes()).hexdigest() == digest


def test_exact_fede_project_notice_and_changed_election(tmp_path):
    document = tmp_path / "LICENSE.md"
    original = (REFERENCES / "fede-gpl3-later.txt").read_bytes()
    text = original.decode("utf-8")
    document.write_bytes(original)
    result = discover_licenses(tmp_path, None)
    assert (result["main_license"], result["license_evidence"]["method"]) == (
        "GPL-3.0-or-later", "explicit_gnu_project_notice")
    assert "or\r\n(at your option) any later version" in text
    document.write_bytes(original.replace(b"or\r\n(at your option) any later version", b"only"))
    assert discover_licenses(tmp_path, None)["main_license"] is None
    document.write_bytes(original)
    (tmp_path / "COPYING").write_text("Different project terms", encoding="utf-8")
    assert discover_licenses(tmp_path, None)["main_license"] is None


def test_exact_dv_project_readme_requires_matching_gpl_body(tmp_path):
    document = tmp_path / "LICENSE"
    readme = tmp_path / "README.md"
    body = (REFERENCES / "dv-gpl-v3-body.txt").read_bytes()
    notice = (REFERENCES / "dv-cpu-rv-gpl3-later-readme.md").read_text(encoding="utf-8")
    document.write_bytes(body)
    assert discover_licenses(tmp_path, None)["main_license"] is None
    readme.write_text(notice, encoding="utf-8")
    result = discover_licenses(tmp_path, None)
    assert result["main_license"] == "GPL-3.0-or-later"
    assert result["license_evidence"]["method"] == "explicit_gnu_project_notice"
    assert "or any later version" in notice
    readme.write_text(notice.replace("or any later version", "only"), encoding="utf-8")
    assert discover_licenses(tmp_path, None)["main_license"] is None
    readme.write_text(notice, encoding="utf-8")
    document.write_bytes(body.replace(b"either version 3 of the License", b"only version 3 of the License"))
    assert discover_licenses(tmp_path, None)["main_license"] is None


def test_nearer_component_document_blocks_gnu_root_notice(tmp_path):
    (tmp_path / "LICENSE.md").write_bytes((REFERENCES / "fede-gpl3-later.txt").read_bytes())
    (tmp_path / "rtl").mkdir()
    (tmp_path / "rtl/LICENSE").write_text("Different component terms", encoding="utf-8")
    (tmp_path / "rtl/core.v").write_text("module core; endmodule", encoding="utf-8")
    result = discover_licenses(tmp_path, None, fallback_sources={"rtl_files": ["rtl/core.v"]})
    assert result["main_license"] is None
