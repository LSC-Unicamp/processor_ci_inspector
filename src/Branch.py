"""Compatibility import for the former flat module path."""

from importlib import import_module as _import_module

_import_module("src._legacy_aliases" if __package__ else "_legacy_aliases").install(__name__, __file__)
