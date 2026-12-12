"""Compatibility import for :mod:`src.static.hdl.language`."""

import sys as _sys

if __package__ == "src":
    from .static.hdl import language as _implementation
else:
    from static.hdl import language as _implementation

_sys.modules[__name__] = _implementation
