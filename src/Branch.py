"""Compatibility import for :mod:`src.discovery.branch`."""

import sys as _sys

if __package__ == "src":
    from .discovery import branch as _implementation
else:
    from discovery import branch as _implementation

_sys.modules[__name__] = _implementation
