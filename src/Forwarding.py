"""Compatibility import for :mod:`src.discovery.forwarding`."""

import sys as _sys

if __package__ == "src":
    from .discovery import forwarding as _implementation
else:
    from discovery import forwarding as _implementation

_sys.modules[__name__] = _implementation
