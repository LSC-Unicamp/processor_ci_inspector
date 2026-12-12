"""Compatibility import for :mod:`src.observation.contract`."""

import sys as _sys

if __package__ == "src":
    from .observation import contract as _implementation
else:
    from observation import contract as _implementation

_sys.modules[__name__] = _implementation
