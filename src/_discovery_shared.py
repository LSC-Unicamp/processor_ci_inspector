"""Compatibility import for :mod:`src.discovery.shared`."""

import sys as _sys

if __package__ == "src":
    from .discovery import shared as _implementation
else:
    from discovery import shared as _implementation

_sys.modules[__name__] = _implementation
