"""Compatibility import for :mod:`src.observation.binding_admission`."""

import sys as _sys

if __package__ == "src":
    from .observation import binding_admission as _implementation
else:
    from observation import binding_admission as _implementation

_sys.modules[__name__] = _implementation
