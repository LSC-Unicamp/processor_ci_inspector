"""Compatibility import for :mod:`src.discovery.forwarding_proof`."""

import sys as _sys

if __package__ == "src":
    from .discovery import forwarding_proof as _implementation
else:
    from discovery import forwarding_proof as _implementation

_sys.modules[__name__] = _implementation
