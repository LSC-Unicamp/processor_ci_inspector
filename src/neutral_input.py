"""Resolve one neutral core into Inspector's immutable simulation input view.

The shared configuration contract owns source selection, parameter binding and
execution policy. Inspector consumes that resolved job and captures final
simulator argv later, at the build boundary.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from processor_ci_configuration_contracts import EffectiveJob, load_core, resolve_job


@dataclass(frozen=True)
class InspectorInputs:
    job: EffectiveJob
    _language_overrides_json: str = "{}"

    @property
    def raw(self) -> dict[str, Any]:
        """Return a detached projection; callers cannot change the resolved job."""
        return self.job.raw

    @property
    def simulation_sources(self) -> list[str]:
        return self.raw["rtl_files"]

    @property
    def original_sources(self) -> list[str] | None:
        """None means absent; [] means the author explicitly selected none."""
        return self.raw.get("source_files")

    @property
    def language_overrides(self) -> dict[str, str]:
        return json.loads(self._language_overrides_json)


def load_inspector_inputs(
    config_file: str | Path,
    *,
    source_root: str | Path,
    source_revision: str,
    frontend: str,
    frontend_version: str,
    defaults: Mapping[str, Any],
    catalog: Mapping[str, Any] | None = None,
    execution: Mapping[str, Any] | None = None,
) -> InspectorInputs:
    """Validate one neutral document and resolve its exact simulation stage.

    The caller supplies the prepared checkout revision and selected frontend.
    Legacy flat input needs a separate explicit adapter; this route never
    guesses the original HDL from generated simulation RTL.
    """
    path = Path(config_file)
    document = json.loads(path.read_text(encoding="utf-8"))
    core = load_core(document, config_key=path.stem)
    request: dict[str, Any] = {"frontend": frontend,
                               "frontend_version": frontend_version}
    if execution is not None:
        request["execution"] = dict(execution)
    job = resolve_job(
        core, stage="simulation", source_revision=source_revision,
        source_root=Path(source_root), catalog=catalog, defaults=dict(defaults),
        request=request, consumer="inspector",
    )
    overrides = core.raw["source_sets"].get("language_overrides", {})
    return InspectorInputs(job, json.dumps(overrides, sort_keys=True))
