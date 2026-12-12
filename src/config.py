"""Compatibility import for :mod:`src.input.config`."""

import sys as _sys

if __package__ == "src":
    from .input import config as _implementation
else:
    from input import config as _implementation

_sys.modules[__name__] = _implementation
