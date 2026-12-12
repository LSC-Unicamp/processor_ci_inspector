"""Compatibility import for :mod:`src.static.license.headers`."""

import sys as _sys

if __package__ == "src":
    from .static.license import headers as _implementation
else:
    from static.license import headers as _implementation

_sys.modules[__name__] = _implementation
