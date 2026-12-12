"""Compatibility import for :mod:`src.static.license.discovery`."""

import sys as _sys

if __package__ == "src":
    from .static.license import discovery as _implementation
else:
    from static.license import discovery as _implementation

_sys.modules[__name__] = _implementation
