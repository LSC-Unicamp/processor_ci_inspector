"""Compatibility import for :mod:`src.observation.live_reader`."""

import sys as _sys

if __package__ == "src":
    from .observation import live_reader as _implementation
else:
    from observation import live_reader as _implementation

_sys.modules[__name__] = _implementation
