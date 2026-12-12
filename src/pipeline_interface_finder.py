"""Compatibility import for :mod:`src.discovery.pipeline_interface`."""

import sys as _sys

if __package__ == "src":
    from .discovery import pipeline_interface as _implementation
else:
    from discovery import pipeline_interface as _implementation

_sys.modules[__name__] = _implementation
