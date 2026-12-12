"""Compatibility import for :mod:`src.observation.backend_policy`."""

import sys as _sys

if __package__ == "src":
    from .observation import backend_policy as _implementation
else:
    from observation import backend_policy as _implementation

_sys.modules[__name__] = _implementation
