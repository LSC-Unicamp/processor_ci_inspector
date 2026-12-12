"""Resolve older flat module names to the feature package implementations."""

import importlib
import sys
from pathlib import Path


_TARGETS = {
    "Branch": "discovery.branch",
    "Datapath": "discovery.datapath",
    "Forwarding": "discovery.forwarding",
    "_discovery_shared": "discovery.shared",
    "config": "input.config",
    "forwarding_proof": "discovery.forwarding_proof",
    "hdl_discovery": "static.hdl.discovery",
    "hdl_frameworks": "static.hdl.frameworks",
    "language": "static.hdl.language",
    "license": "static.license.legacy",
    "license_discovery": "static.license.discovery",
    "license_headers": "static.license.headers",
    "neutral_input": "input.neutral_input",
    "neutral_workflow": "input.neutral_workflow",
    "pipeline_interface_finder": "discovery.pipeline_interface",
}


def install(alias_name: str, source_file: str) -> None:
    """Keep package and PYTHONPATH=src imports bound to their original objects."""
    package_name, _, old_name = alias_name.rpartition(".")
    old_name = Path(source_file).stem if alias_name == "__main__" else old_name or alias_name
    implementation = _TARGETS[old_name]
    target = f"{package_name}.{implementation}" if package_name else implementation
    sys.modules[alias_name] = importlib.import_module(target)
