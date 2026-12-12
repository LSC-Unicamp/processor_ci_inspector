"""Preserve the documented command and import path for compare_license_only."""

import importlib as _importlib
from pathlib import Path as _Path
import runpy as _runpy
import sys as _sys

_repo_root = _Path(__file__).resolve().parents[1]
if str(_repo_root) not in _sys.path:
    _sys.path.insert(0, str(_repo_root))

_target = "scripts.reproduce.license.compare_license_only"
if __name__ == "__main__":
    _runpy.run_module(_target, run_name="__main__")
else:
    _sys.modules[__name__] = _importlib.import_module(_target)
