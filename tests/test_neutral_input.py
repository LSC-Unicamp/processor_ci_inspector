"""Inspector's neutral simulation boundary; no RTL compilation is implied."""

import json

import pytest

from processor_ci_configuration_contracts import ContractError
from src.neutral_input import load_inspector_inputs


def _document():
    return {
        "kind": "core-config", "schema_version": "1.1.0",
        "config_key": "sample", "name": "Sample", "folder": "sample",
        "repository": "https://example.invalid/sample", "source_revision": "abc123",
        "source_sets": {
            "files": [{"file": "pkg.vhd", "library": "support"},
                      {"file": "top.vhd", "library": "cpu"}],
            "source_files": ["generator.scala", "generator.scala"],
            "include_dirs": ["include"],
            "stages": {"simulation": {
                "exclude": ["top.vhd"],
                "include": [{"file": "sim.vhd", "library": "cpu"}],
            }},
        },
        "elaboration": {"top": "sim_top"},
        "tool_options": {"simulation": {
            "defines": ["SIMULATION", "FEATURE=1"],
            "flags": {"ghdl": ["--std=08"], "verilator": ["-Wno-fatal"]},
        }},
    }


def _setup(tmp_path, document):
    config = tmp_path / "sample.json"
    config.write_text(json.dumps(document), encoding="utf-8")
    root = tmp_path / "checkout"
    root.mkdir()
    for name in ("pkg.vhd", "top.vhd", "sim.vhd", "generator.scala"):
        (root / name).touch()
    (root / "include").mkdir()
    return config, root


def _load(config, root):
    return load_inspector_inputs(
        config, source_root=root, source_revision="abc123", frontend="ghdl",
        frontend_version="6.0.0", defaults={"timeout_seconds": 120},
    )


def test_v11_preserves_source_roles_order_libraries_and_options(tmp_path):
    config, root = _setup(tmp_path, _document())
    inputs = _load(config, root)
    assert inputs.simulation_sources == ["pkg.vhd", "sim.vhd"]
    assert inputs.original_sources == ["generator.scala", "generator.scala"]
    assert inputs.raw["vhdl_libraries"] == {"pkg.vhd": "support", "sim.vhd": "cpu"}
    assert inputs.raw["include_dirs"] == ["include"]
    assert inputs.raw["top"] == "sim_top"
    assert inputs.raw["tool_options"] == {
        "defines": ["SIMULATION", "FEATURE=1"], "flags": ["--std=08"],
    }
    assert inputs.raw["consumer"] == "inspector"
    assert inputs.raw["execution"]["timeout_seconds"] == 120
    original_digest = inputs.job.digest
    inputs.raw["rtl_files"].append("untrusted.vhd")
    assert inputs.simulation_sources == ["pkg.vhd", "sim.vhd"]
    assert inputs.job.digest == original_digest


def test_absent_and_explicit_empty_original_sources_stay_distinct(tmp_path):
    document = _document()
    del document["source_sets"]["source_files"]
    config, root = _setup(tmp_path, document)
    assert _load(config, root).original_sources is None
    document["source_sets"]["source_files"] = []
    config.write_text(json.dumps(document), encoding="utf-8")
    assert _load(config, root).original_sources == []


def test_flat_input_and_missing_prepared_source_fail_closed(tmp_path):
    config, root = _setup(tmp_path, _document())
    config.write_text(json.dumps({"schema_version": "2.0.0", "config_key": "sample",
                                  "files": ["pkg.vhd"]}),
                      encoding="utf-8")
    with pytest.raises(ContractError, match="schema"):
        _load(config, root)
    config.write_text(json.dumps(_document()), encoding="utf-8")
    (root / "sim.vhd").unlink()
    with pytest.raises(ContractError, match="missing_source"):
        _load(config, root)
