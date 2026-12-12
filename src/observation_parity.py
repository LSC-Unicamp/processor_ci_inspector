"""Compatibility import for :mod:`src.observation.parity`."""

import sys as _sys

if __package__ == "src":
    from .observation import parity as _implementation
else:
    from observation import parity as _implementation

_sys.modules[__name__] = _implementation
