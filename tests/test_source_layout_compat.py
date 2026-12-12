"""Existing module and script imports resolve to their moved implementations."""

import importlib

import pytest


@pytest.mark.parametrize(("old", "new"), (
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
))
def test_source_import_identity(old, new):
    assert importlib.import_module(f"src.{old}") is importlib.import_module(
        f"src.{new}"
    )
