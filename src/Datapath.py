"""Compatibility import for :mod:`src.discovery.datapath`."""

import sys as _sys

if __package__ == "src":
    from .discovery import datapath as _implementation
else:
    from discovery import datapath as _implementation

_sys.modules[__name__] = _implementation
