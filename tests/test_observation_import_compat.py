"""The documented flat observation imports remain the canonical module objects."""

import importlib

import pytest


@pytest.mark.parametrize(("old", "new"), (
    ("observation_contract", "contract"),
    ("observation_binding_admission", "binding_admission"),
    ("observation_sv_source_binding", "sv_source_binding"),
    ("observation_backend_policy", "backend_policy"),
    ("observation_provider", "provider"),
    ("observation_parity", "parity"),
    ("fst_observation_reader", "fst_reader"),
    ("ghw_observation_reader", "ghw_reader"),
    ("live_observation_reader", "live_reader"),
))
def test_flat_import_resolves_to_feature_module(old, new):
    assert importlib.import_module(f"src.{old}") is importlib.import_module(
        f"src.observation.{new}"
    )
