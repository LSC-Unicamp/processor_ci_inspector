"""labeler.src package init"""

from ._legacy_aliases import enable as _enable_legacy_imports

_enable_legacy_imports()

__all__ = [
    "main",
    "language",
    "license",
    "cocotb_labeler",
    "cocotb_makefile_creator",
    "config",
    "simulate",
    "observation",
    "input",
    "static",
    "discovery",
]
