"""Finite GNU declaration checks through static license discovery.

Official body files are an optional, hash-checked local audit cache. No test
downloads data or treats an unpinned file as an SPDX reference.
"""

import hashlib
import json
from pathlib import Path

import pytest

from src.hdl_discovery import discover_direct_hdl
from src.license_discovery import discover_licenses
from src.neutral_input import load_inspector_inputs


_SPDX_TEXT = Path("/tmp/opencode/lic_corpus_audit/text")
_GNU_PAIRS = {
    "GPL-2.0": "aaf135472f81c5b4a0dca9367e5bb5e9750032b5bebe5442b36e4c0a47430df3",
    "GPL-3.0": "fb981668c18a279e285fc4d83fba1e836cc84dd4daa73c9697d3cfd2d8aca6e0",
    "LGPL-2.1": "5749785c8bdefafcb5d798270ed0a967036fe2ca63dcedade1627565dfef81d2",
    "LGPL-3.0": "996af0513df21f7496288951c41428a03c174e9e4a9d63665c57d670f845ccb1",
}


def _configured_checkout(tmp_path, header=""):
    root = tmp_path / "checkout"
    source = root / "rtl" / "cpu.sv"
    source.parent.mkdir(parents=True)
    source.write_text(header + "\nmodule cpu; endmodule\n", encoding="utf-8")
    config = tmp_path / "sample.json"
    config.write_text(json.dumps({
        "kind": "core-config", "schema_version": "1.1.0",
        "config_key": "sample", "name": "Sample", "folder": "sample",
        "repository": "https://example.invalid/sample", "source_revision": "abc123",
        "source_sets": {"files": ["rtl/cpu.sv"]}, "elaboration": {"top": "cpu"},
    }), encoding="utf-8")
    inputs = load_inspector_inputs(
        config, source_root=root, source_revision="abc123",
        frontend="verilator", frontend_version="5.054", defaults={},
    )
    return root, inputs, discover_direct_hdl(inputs, root)


@pytest.mark.parametrize("family,digest", _GNU_PAIRS.items())
def test_official_body_does_not_elect_project_terms(tmp_path, family, digest):
    only = _SPDX_TEXT / f"{family}-only.txt"
    later = _SPDX_TEXT / f"{family}-or-later.txt"
    if not only.is_file() or not later.is_file():
        pytest.skip("pinned local SPDX v3.27.0 GNU text pair unavailable")
    only_bytes, later_bytes = only.read_bytes(), later.read_bytes()
    assert only_bytes == later_bytes
    assert hashlib.sha256(only_bytes).hexdigest() == digest

    root = tmp_path / "checkout"
    root.mkdir()
    (root / "LICENSE").write_bytes(only_bytes)
    result = discover_licenses(root, None)
    assert result["main_license"] is None
    assert result["other_licenses"] == []
    assert result["license_status"] == "unrecognized"
    evidence = result["license_evidence"]
    assert evidence["unrecognized_paths"] == ["LICENSE"]
    assert evidence["scan_complete"] is True


@pytest.mark.parametrize("family", _GNU_PAIRS)
@pytest.mark.parametrize("election", ("only", "or-later"))
def test_explicit_top_source_keeps_version_and_election(tmp_path, family, election):
    expression = f"{family}-{election}"
    root, inputs, hdl = _configured_checkout(
        tmp_path, f"// SPDX-License-Identifier: {expression}",
    )
    result = discover_licenses(root, inputs, hdl)
    assert result["main_license"] == expression
    assert result["other_licenses"] == []
    assert result["license_status"] == "detected"
    assert result["license_evidence"]["method"] == "top_source_spdx"
    assert result["license_evidence"]["paths"] == ["rtl/cpu.sv"]


@pytest.mark.parametrize("expression", (
    "GPL-2.0-or-later OR MIT",
    "GPL-2.0-only AND MIT",
))
def test_explicit_operator_is_preserved(tmp_path, expression):
    root, inputs, hdl = _configured_checkout(
        tmp_path, f"// SPDX-License-Identifier: {expression}",
    )
    result = discover_licenses(root, inputs, hdl)
    assert result["main_license"] == expression
    assert result["other_licenses"] == []
    assert result["license_status"] == "detected"


@pytest.mark.parametrize("header,others", (
    ("// SPDX-License-Identifier: GPL-2.0-later", []),
    ("// SPDX-License-Identifier: GPL-2.0-later\n"
     "// SPDX-License-Identifier: GPL-3.0-only", ["GPL-3.0-only"]),
    ("// SPDX-License-Identifier: GPL-2.0-only\n"
     "// SPDX-License-Identifier: GPL-2.0-or-later",
     ["GPL-2.0-only", "GPL-2.0-or-later"]),
))
def test_invalid_or_conflicting_top_declarations_fail_closed(tmp_path, header, others):
    root, inputs, hdl = _configured_checkout(tmp_path, header)
    result = discover_licenses(root, inputs, hdl)
    assert result["main_license"] is None
    assert result["other_licenses"] == others
    assert result["license_status"] == "ambiguous"
    assert result["license_evidence"]["method"] == "invalid_or_conflicting_top_spdx"


def test_applicable_readme_declares_gnu_election(tmp_path):
    root, inputs, hdl = _configured_checkout(tmp_path)
    (root / "README.md").write_text(
        "# Sample\n\n## License\n\nLicense: GPL-3.0-or-later\n", encoding="utf-8",
    )
    result = discover_licenses(root, inputs, hdl)
    assert result["main_license"] == "GPL-3.0-or-later"
    assert result["other_licenses"] == []
    assert result["license_status"] == "inferred"
    assert result["license_evidence"]["paths"] == ["README.md"]


def test_separate_dependency_is_other_not_processor_election(tmp_path):
    root, inputs, hdl = _configured_checkout(
        tmp_path, "// SPDX-License-Identifier: GPL-3.0-or-later",
    )
    vendor = root / "vendor"
    vendor.mkdir()
    (vendor / "copier.sv").write_text(
        "// SPDX-License-Identifier: GPL-2.0-only\nmodule copier; endmodule\n",
        encoding="utf-8",
    )
    result = discover_licenses(root, inputs, hdl)
    assert result["main_license"] == "GPL-3.0-or-later"
    assert result["other_licenses"] == ["GPL-2.0-only"]
    assert result["license_status"] == "detected"
    assert result["license_evidence"]["paths"] == ["rtl/cpu.sv"]
