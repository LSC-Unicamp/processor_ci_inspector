"""Resolve one neutral core into Inspector's immutable simulation input view.

The shared configuration contract owns source selection, parameter binding and
execution policy. Inspector consumes that resolved job and captures final
simulator argv later, at the build boundary.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from processor_ci_configuration_contracts import CoreDocument, EffectiveJob, load_core, resolve_job


@dataclass(frozen=True)
class InspectorInputs:
    job: EffectiveJob
    _language_overrides_json: str = "{}"
    generated: bool = False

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


def read_neutral_core(config_file: str | Path) -> CoreDocument:
    path = Path(config_file)
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", path.stem):
        raise ValueError(f"unsupported Inspector configuration key: {path.stem!r}")
    return load_core(json.loads(path.read_text(encoding="utf-8")), config_key=path.stem)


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
    return resolve_inspector_inputs(
        read_neutral_core(config_file), source_root=source_root,
        source_revision=source_revision, frontend=frontend, frontend_version=frontend_version,
        defaults=defaults, catalog=catalog, execution=execution,
    )


def resolve_inspector_inputs(
    core: CoreDocument,
    *,
    source_root: str | Path,
    source_revision: str,
    frontend: str,
    frontend_version: str,
    defaults: Mapping[str, Any],
    catalog: Mapping[str, Any] | None = None,
    execution: Mapping[str, Any] | None = None,
) -> InspectorInputs:
    request: dict[str, Any] = {"frontend": frontend,
                               "frontend_version": frontend_version}
    if execution is not None:
        request["execution"] = dict(execution)
    job = resolve_job(
        core, stage="simulation", source_revision=source_revision,
        source_root=Path(source_root), catalog=catalog, defaults=dict(defaults),
        request=request, consumer="inspector",
    )
    raw = core.raw
    overrides = raw["source_sets"].get("language_overrides", {})
    generated = (raw.get("preparation", {}).get("generator") is not None
                 or bool(job.raw["design"]["generator_inputs"]))
    return InspectorInputs(job, json.dumps(overrides, sort_keys=True), generated)
