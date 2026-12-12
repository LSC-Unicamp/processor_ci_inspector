"""Import compatibility for former flat Inspector module names."""

import importlib
import importlib.abc
import importlib.util
import sys
from pathlib import Path


_SOURCE_DIR = Path(__file__).resolve().parent
_TARGETS = {
    "Branch": "discovery.branch",
    "Datapath": "discovery.datapath",
    "Forwarding": "discovery.forwarding",
    "_discovery_shared": "discovery.shared",
    "config": "input.config",
    "forwarding_proof": "discovery.forwarding_proof",
    "hdl_discovery": "static.hdl.discovery",
    "hdl_frameworks": "static.hdl.frameworks",
    "fst_observation_reader": "observation.fst_reader",
    "ghw_observation_reader": "observation.ghw_reader",
    "language": "static.hdl.language",
    "license": "static.license.legacy",
    "license_discovery": "static.license.discovery",
    "license_headers": "static.license.headers",
    "live_observation_reader": "observation.live_reader",
    "neutral_input": "input.neutral_input",
    "neutral_workflow": "input.neutral_workflow",
    "observation_backend_policy": "observation.backend_policy",
    "observation_binding_admission": "observation.binding_admission",
    "observation_contract": "observation.contract",
    "observation_parity": "observation.parity",
    "observation_provider": "observation.provider",
    "observation_sv_source_binding": "observation.sv_source_binding",
    "pipeline_interface_finder": "discovery.pipeline_interface",
}


def _source_on_path() -> bool:
    return any(Path(entry or ".").resolve() == _SOURCE_DIR for entry in sys.path)


class _AliasLoader(importlib.abc.Loader):
    def __init__(self, target: str):
        self.target = target

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        sys.modules[module.__name__] = importlib.import_module(self.target)


class _AliasFinder(importlib.abc.MetaPathFinder):
    _inspector_legacy_alias_finder = True

    def find_spec(self, fullname, path=None, target=None):
        if fullname.startswith("src.") and fullname.count(".") == 1:
            implementation = _TARGETS.get(fullname[4:])
            if implementation is not None:
                return importlib.util.spec_from_loader(
                    fullname, _AliasLoader(f"src.{implementation}")
                )
        elif fullname in _TARGETS and _source_on_path():
            return importlib.util.spec_from_loader(
                fullname, _AliasLoader(_TARGETS[fullname])
            )
        return None


def enable() -> None:
    """Register one resolver for qualified and source-root bare imports."""
    if not any(getattr(item, "_inspector_legacy_alias_finder", False)
               for item in sys.meta_path):
        sys.meta_path.insert(0, _AliasFinder())
