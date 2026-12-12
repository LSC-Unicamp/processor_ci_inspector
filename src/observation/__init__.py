"""Bounded, source-bound live and waveform observation backends.

The public contracts are defined in the feature modules. The old ``src.*``
module paths remain available for existing callers and saved test harnesses.
"""

if __package__ == "observation":
    from _legacy_aliases import enable as _enable_legacy_imports

    _enable_legacy_imports()
