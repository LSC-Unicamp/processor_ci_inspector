"""Bounded LICENSE-3A slice: compact/legacy license serialization and retention.

Focused fixtures save the neutral compact ``main_license``/``other_licenses``
report, exercise the legacy ``license_types`` writer and its deterministic
first-seen dedup across fixed ``PYTHONHASHSEED`` values, project both shapes
through the CSV evaluator consumer, and retain static license evidence through
two distinct failure paths (configured-source resolution failure and a fake
frontend compile failure). No real simulator is built and no pinned report is
rerun; see docs/license3a_serialization_checkpoint.md for the recorded limits.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

from scripts.compare_reference_csv import evaluate
from scripts.inspect_static import main as inspect_static
from src.neutral_input import load_inspector_inputs

# The legacy writer module uses flat imports, so src/ must be importable
# (same pattern as tests/test_partial_labels.py and tests/test_hdl4a_serialization.py).
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import main as legacy_main  # noqa: E402

# Canonical MIT license text recognized by the pinned offline licenseclassifier
# corpus (tests/test_license_text_adapter.py). Inlined so the configured-source
# fallback fixture can rely on the repository document tier without a top-source
# SPDX declaration.
MIT_TEXT = """MIT License

Copyright (c) 2016 Spinal HDL contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE."""

# A legacy license_types list with duplicates and repeated entries. First-seen
# dedup keeps each value at its first position, deterministically.
_LEGACY_LICENSE_TYPES = ["MIT", "Apache-2.0", "MIT", "BSD-3-Clause",
                         "GPL-3.0-only", "Apache-2.0"]
_LEGACY_FIRST_SEEN = ["MIT", "Apache-2.0", "BSD-3-Clause", "GPL-3.0-only"]


# ---------------------------------------------------------------------------
# Legacy writer: deterministic first-seen dedup (no list(set(...)) reordering)
# ---------------------------------------------------------------------------

def test_legacy_writer_deduplicates_license_types_in_first_seen_order(tmp_path):
    output = tmp_path / "legacy_reports"
    legacy_main.generate_labels_file("sample", list(_LEGACY_LICENSE_TYPES), 32,
                                     False, "Verilog", str(output))
    saved = json.loads((output / "sample" / "sample_labels.json")
                       .read_text(encoding="utf-8"))["sample"]
    # Deduplication keeps first-seen order, not the nondeterministic set order.
    assert saved["license_types"] == _LEGACY_FIRST_SEEN
    # The rest of the legacy label shape and meaning is unchanged.
    assert saved["bits"] == 32
    assert saved["cache"] is False
    assert saved["language"] == "Verilog"
    assert saved["cache_dimensions"] == "Undetected"
    # The legacy report carries no compact neutral license keys.
    assert "main_license" not in saved
    assert "other_licenses" not in saved


# Runs generate_labels_file in one subprocess per PYTHONHASHSEED so string-set
# iteration order (and any list(set(...)) reordering) would differ per seed.
_LEGACY_SEED_PROBE = (
    "import json, sys\n"
    "sys.path.insert(0, sys.argv[1])\n"
    "import main\n"
    "main.generate_labels_file('sample', json.loads(sys.argv[2]), 32, False, "
    "'Verilog', sys.argv[3])\n"
)


def test_legacy_writer_license_types_repeat_across_hash_seeds(tmp_path):
    src = str(Path(__file__).resolve().parents[1] / "src")
    payloads = json.dumps(_LEGACY_LICENSE_TYPES)
    saved_bytes = []
    for seed in ("0", "1", "2", "42"):
        out = tmp_path / f"seed_{seed}"
        env = {**os.environ, "PYTHONHASHSEED": seed}
        result = subprocess.run(
            [sys.executable, "-c", _LEGACY_SEED_PROBE, src, payloads, str(out)],
            env=env, capture_output=True, text=True, timeout=30,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        saved_bytes.append((out / "sample" / "sample_labels.json").read_bytes())
    # Every seed serializes the identical legacy report with first-seen order.
    assert saved_bytes[0] == saved_bytes[1] == saved_bytes[2] == saved_bytes[3]
    assert json.loads(saved_bytes[0])["sample"]["license_types"] == _LEGACY_FIRST_SEEN


# ---------------------------------------------------------------------------
# Neutral compact serialization: main_license / other_licenses
# ---------------------------------------------------------------------------

def _neutral_fixture(base, tag, files, *, top="cpu"):
    """Write one minimal neutral core-config/v1 1.1.0 fixture and resolve it."""
    root = base / tag / "checkout"
    root.mkdir(parents=True)
    for path, contents in files.items():
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(contents, encoding="utf-8")
    document = {
        "kind": "core-config", "schema_version": "1.1.0",
        "config_key": "sample", "name": "Sample", "folder": "checkout",
        "repository": "https://example.invalid/sample", "source_revision": "abc123",
        "source_sets": {"files": list(files)}, "elaboration": {"top": top},
    }
    config = base / tag / "sample.json"
    config.write_text(json.dumps(document), encoding="utf-8")
    inputs = load_inspector_inputs(
        config, source_root=root, source_revision="abc123", frontend="verilator",
        frontend_version="5.054", defaults={},
    )
    return inputs, root, config


def _static_argv(config, source_root, reports_dir):
    return ["--config", str(config), "--source-root", str(source_root),
            "--source-revision", "abc123", "--frontend", "verilator",
            "--frontend-version", "5.054", "--reports-dir", str(reports_dir)]


_LICENSE_FIXTURE = {
    "core.sv": "// SPDX-License-Identifier: Apache-2.0\nmodule cpu; endmodule\n",
    "vendor/dep.sv": "// SPDX-License-Identifier: MIT\nmodule dep; endmodule\n",
}


def test_neutral_compact_license_serialization_saves_main_and_other(tmp_path):
    _, root, config = _neutral_fixture(tmp_path, "compact", _LICENSE_FIXTURE)
    assert inspect_static(_static_argv(config, root, tmp_path / "reports")) == 0
    saved_path = tmp_path / "reports" / "sample" / "sample_labels.json"
    result = json.loads(saved_path.read_text(encoding="utf-8"))["sample"]
    # The top-source SPDX declaration is the main license; the configured
    # non-top dependency header is inventory in other_licenses.
    assert result["main_license"] == "Apache-2.0"
    assert result["license_status"] == "detected"
    assert result["other_licenses"] == ["MIT"]
    evidence = result["license_evidence"]
    assert evidence["source_revision"] == "abc123"
    assert evidence["scan_complete"]
    assert evidence["paths"] == ["core.sv"]


def test_neutral_license_serialization_repeats_byte_for_byte(tmp_path):
    _, root_a, config_a = _neutral_fixture(tmp_path / "tree_a", "compact",
                                           _LICENSE_FIXTURE)
    _, root_b, config_b = _neutral_fixture(tmp_path / "tree_b", "compact",
                                           _LICENSE_FIXTURE)
    assert inspect_static(_static_argv(config_a, root_a, tmp_path / "reports_a")) == 0
    assert inspect_static(_static_argv(config_b, root_b, tmp_path / "reports_b")) == 0
    saved_a = (tmp_path / "reports_a" / "sample" / "sample_labels.json").read_bytes()
    saved_b = (tmp_path / "reports_b" / "sample" / "sample_labels.json").read_bytes()
    # Identical documents at separate paths serialize to identical bytes.
    assert saved_a == saved_b
    assert saved_a.endswith(b"\n")
    assert json.loads(saved_a)["sample"]["main_license"] == "Apache-2.0"


# ---------------------------------------------------------------------------
# Static license evidence retained through two distinct failure paths
# ---------------------------------------------------------------------------

def _neutral_scaffold(tmp_path):
    """Wrapper dir, fake verilator and CLI environment for one neutral run."""
    wrappers = tmp_path / "wrappers"
    internal = wrappers / "internal"
    internal.mkdir(parents=True)
    (wrappers / "sample.sv").write_text(
        "module processorci_top; cpu u_cpu(); endmodule\n", encoding="utf-8")
    for name in ("ahblite_to_wishbone.sv", "axi4lite_to_wishbone.sv",
                 "axi4_to_wishbone.sv", "memory.hex"):
        (internal / name).touch()
    binaries = tmp_path / "bin"
    binaries.mkdir()
    frontend = binaries / "verilator"
    frontend.write_text(
        "#!/bin/sh\n"
        "case \"$1\" in\n"
        "  --version) echo 'Verilator 5.054 test fixture';;\n"
        "  -getenv) echo /unused;;\n"
        "  -cc) exit 7;;\n"
        "esac\n",
        encoding="utf-8",
    )
    frontend.chmod(0o755)
    env = {**os.environ,
           "PATH": f"{binaries}:{Path(sys.executable).parent}:{os.environ['PATH']}"}
    cli = Path(__file__).resolve().parents[1] / "src" / "main.py"
    return cli, env, wrappers


def _run_neutral(tmp_path, cli, env, wrappers, source, document):
    config = tmp_path / "sample.json"
    config.write_text(json.dumps(document), encoding="utf-8")
    output = tmp_path / "labels"
    args = [
        sys.executable, str(cli), "--input-format", "neutral", "--frontend", "verilator",
        "--source-revision", "abc123", "-s", "sample", "-d", str(source.parent),
        "-c", str(config), "-t", str(wrappers), "-o", str(output),
    ]
    result = subprocess.run(args, env=env, capture_output=True, text=True, timeout=60)
    report = output / "sample" / "sample_labels.json"
    return result, report


def test_configured_source_resolution_failure_retains_license_evidence(tmp_path):
    # An unknown stage exclusion makes core.sources("simulation") raise
    # ContractError, so characterize_static falls back to the repository license
    # scan; resolve_job then fails before any frontend compilation.
    source = tmp_path / "prepared" / "checkout"
    source.mkdir(parents=True)
    (source / "core.sv").write_text(_LICENSE_FIXTURE["core.sv"], encoding="utf-8")
    (source / "LICENSE").write_text(MIT_TEXT, encoding="utf-8")
    document = {
        "kind": "core-config", "schema_version": "1.1.0",
        "config_key": "sample", "name": "Sample", "folder": "checkout",
        "repository": "https://example.invalid/sample", "source_revision": "abc123",
        "source_sets": {"files": ["core.sv"],
                        "stages": {"simulation": {"exclude": ["nonexistent.v"]}}},
        "elaboration": {"top": "cpu"},
    }
    cli, env, wrappers = _neutral_scaffold(tmp_path)
    result, report = _run_neutral(tmp_path, cli, env, wrappers, source, document)
    assert result.returncode == 1, result.stdout + result.stderr
    labels = json.loads(report.read_text(encoding="utf-8"))["sample"]
    # The repository license scan survived the configured-source failure: the
    # root document supplies the main license and the source header is inventory.
    assert labels["main_license"] == "MIT"
    assert labels["other_licenses"] == ["Apache-2.0"]
    assert labels["license_status"] == "inferred"
    assert labels["license_evidence"]["source_revision"] == "abc123"
    # Distinguishing this path: the run failed at source resolution, before any
    # frontend compilation, so no frontend invocation was recorded.
    assert labels["simulation"]["state"] == "failed"
    assert labels["analysis"]["state"] == "partial"
    assert "unknown_exclusion" in labels["simulation"]["reason"]
    assert labels["simulation"]["frontend_invocations"] == []


def test_fake_frontend_compile_failure_retains_license_evidence(tmp_path):
    # A valid configuration reaches compilation; the fake frontend exits 7 at the
    # -cc step. The static license labels written before simulation survive.
    source = tmp_path / "prepared" / "checkout"
    source.mkdir(parents=True)
    (source / "core.sv").write_text(_LICENSE_FIXTURE["core.sv"], encoding="utf-8")
    (source / "vendor").mkdir()
    (source / "vendor" / "dep.sv").write_text(_LICENSE_FIXTURE["vendor/dep.sv"],
                                              encoding="utf-8")
    document = {
        "kind": "core-config", "schema_version": "1.1.0",
        "config_key": "sample", "name": "Sample", "folder": "checkout",
        "repository": "https://example.invalid/sample", "source_revision": "abc123",
        "source_sets": {"files": ["core.sv", "vendor/dep.sv"]},
        "elaboration": {"top": "cpu"},
    }
    cli, env, wrappers = _neutral_scaffold(tmp_path)
    result, report = _run_neutral(tmp_path, cli, env, wrappers, source, document)
    assert result.returncode == 1, result.stdout + result.stderr
    labels = json.loads(report.read_text(encoding="utf-8"))["sample"]
    # The compact license serialization is retained through the failed compile.
    assert labels["main_license"] == "Apache-2.0"
    assert labels["other_licenses"] == ["MIT"]
    assert labels["license_status"] == "detected"
    assert labels["license_evidence"]["source_revision"] == "abc123"
    # Distinguishing this path: the run failed at compilation, so the -cc
    # frontend invocation is recorded.
    assert labels["simulation"]["state"] == "failed"
    assert labels["analysis"]["state"] == "partial"
    assert any(call["argv"][1] == "-cc"
               for call in labels["simulation"]["frontend_invocations"])


# ---------------------------------------------------------------------------
# Consumer projection: legacy license_types is not a main-license claim
# ---------------------------------------------------------------------------

def test_consumer_does_not_promote_legacy_license_types(tmp_path):
    reports = tmp_path / "reports"
    # Legacy writer output: license_types present, no main_license.
    legacy_main.generate_labels_file("legacy_core", list(_LEGACY_LICENSE_TYPES), 32,
                                     False, "Verilog", str(reports))
    # Neutral compact output: main_license present.
    (reports / "neutral_core").mkdir(parents=True)
    (reports / "neutral_core" / "neutral_core_labels.json").write_text(
        json.dumps({"neutral_core": {"main_license": "Apache-2.0",
                                     "other_licenses": ["MIT"]}}), encoding="utf-8")
    expected = tmp_path / "expected.csv"
    expected.write_text(
        "config,license\nlegacy_core,MIT\nneutral_core,Apache 2.0\n", encoding="utf-8")

    comparison = evaluate(expected, reports)
    fields = {item["config"]: item["fields"]["license"] for item in comparison["results"]}
    # The evaluator reads only main_license; a legacy license_types list is
    # deliberately not promoted to a main-license claim (unavailable, not match).
    assert fields["legacy_core"]["status"] == "unavailable"
    # The compact neutral main_license projects through the consumer, with the
    # license alias normalizing "Apache 2.0" to the saved "Apache-2.0".
    assert fields["neutral_core"]["status"] == "match"
    assert fields["neutral_core"]["report_path"] == "main_license"
