"""Compatibility import for :mod:`src.static.license.legacy`."""

import sys as _sys

if __package__ == "src":
    from .static.license import legacy as _implementation
else:
    from static.license import legacy as _implementation

_sys.modules[__name__] = _implementation
