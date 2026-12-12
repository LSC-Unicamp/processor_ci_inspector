"""Compatibility import for :mod:`src.input.neutral_input`."""

import sys as _sys

if __package__ == "src":
    from .input import neutral_input as _implementation
else:
    from input import neutral_input as _implementation

_sys.modules[__name__] = _implementation
