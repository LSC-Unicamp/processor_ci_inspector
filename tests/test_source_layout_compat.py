"""Existing module and script imports resolve to their moved implementations."""

import importlib
import os
from pathlib import Path
import subprocess
import sys

import pytest


ALIASES = (
    ("config", "input.config"),
    ("neutral_input", "input.neutral_input"),
    ("neutral_workflow", "input.neutral_workflow"),
    ("hdl_discovery", "static.hdl.discovery"),
    ("hdl_frameworks", "static.hdl.frameworks"),
    ("language", "static.hdl.language"),
    ("license", "static.license.legacy"),
    ("license_discovery", "static.license.discovery"),
    ("license_headers", "static.license.headers"),
    ("Branch", "discovery.branch"),
    ("Datapath", "discovery.datapath"),
    ("Forwarding", "discovery.forwarding"),
    ("_discovery_shared", "discovery.shared"),
    ("forwarding_proof", "discovery.forwarding_proof"),
    ("pipeline_interface_finder", "discovery.pipeline_interface"),
)


@pytest.mark.parametrize(("old", "new"), ALIASES)
def test_source_import_identity(old, new):
    assert importlib.import_module(f"src.{old}") is importlib.import_module(
        f"src.{new}"
    )


def test_bare_import_identity_with_source_on_pythonpath(tmp_path):
    source = Path(__file__).resolve().parents[1] / "src"
    code = (
        "import importlib\n"
        f"for old, new in {ALIASES!r}:\n"
        "    assert importlib.import_module(old) is importlib.import_module(new)\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", code], cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": str(source), "PYTHONDONTWRITEBYTECODE": "1"},
        capture_output=True, text=True, timeout=20,
    )
    assert result.returncode == 0, result.stdout + result.stderr
