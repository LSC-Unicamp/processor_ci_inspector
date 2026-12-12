"""Compatibility import for :mod:`src.observation.sv_source_binding`."""

import sys as _sys

if __package__ == "src":
    from .observation import sv_source_binding as _implementation
else:
    from observation import sv_source_binding as _implementation

_sys.modules[__name__] = _implementation
