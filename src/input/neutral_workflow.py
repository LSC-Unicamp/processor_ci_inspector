"""Neutral Inspector run inputs and static report fields."""

from __future__ import annotations

import json
import os
import shlex
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from processor_ci_configuration_contracts import ContractError, CoreDocument

if __package__ == "src.input":
    from ..static.hdl.discovery import discover_direct_hdl, discover_source_hdl
    from ..static.license.discovery import discover_licenses
    from .neutral_input import InspectorInputs
else:
    from hdl_discovery import discover_direct_hdl, discover_source_hdl
    from license_discovery import discover_licenses
    from neutral_input import InspectorInputs


@dataclass(frozen=True)
class NeutralRun:
    core: CoreDocument
    frontend: str
    source_revision: str | None = None
    catalog: dict[str, Any] | None = None
    execution: dict[str, int] | None = None


def source_revision(source_root: Path, requested: str | None) -> str:
    """Report the checkout commit or the caller's prepared archive revision."""
    if not source_root.is_dir():
        raise FileNotFoundError(f"prepared source root is missing: {source_root}")
    if (source_root / ".git").exists():
        environment = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        checkout, actual = subprocess.check_output(
            ["git", "-C", str(source_root), "rev-parse", "--show-toplevel", "HEAD"],
            env=environment, text=True, timeout=10,
        ).splitlines()
        if Path(checkout).resolve() != source_root.resolve():
            raise ValueError(f"Git checkout root differs from prepared source root: {checkout}")
        if requested is not None and requested != actual:
            raise ValueError(f"prepared checkout is at {actual}, expected {requested}")
        return actual
    if not requested:
        raise ValueError("a prepared archive requires --source-revision")
    return requested


def frontend_identity(frontend: str) -> tuple[Path, str]:
    binary = shutil.which(frontend)
    if binary is None:
        raise FileNotFoundError(f"required Inspector frontend is unavailable: {frontend}")
    path = Path(binary).absolute()
    version = subprocess.run(
        [str(path), "--version"], check=True, capture_output=True, text=True, timeout=10,
    ).stdout.strip()
    if not version:
        raise ValueError(f"{frontend} returned no version information")
    return path, version.splitlines()[0]


def characterize_static(
    source_root: Path,
    inputs: InspectorInputs | None,
    *,
    core: CoreDocument | None = None,
    source_revision_verified: bool = True,
    prepared_revision: str | None = None,
) -> dict[str, Any]:
    if inputs is not None:
        result = discover_direct_hdl(inputs, source_root)
        result["hdl_evidence"]["effective_job_digest"] = inputs.job.digest
        if source_revision_verified:
            result.update(discover_licenses(source_root, inputs, result))
    else:
        if core is None:
            raise ValueError("static characterization requires configured source evidence")
        raw = core.raw
        sources = {}
        if source_revision_verified and "source_sets" in raw:
            try:
                sources = core.sources("simulation")
            except ContractError:
                # Invalid stage membership leaves the repository license scan usable.
                pass
        top = raw.get("elaboration", {}).get("top") if sources else None
        if raw.get("design", {}).get("selected_values"):
            top = None  # The configured top can change through a catalog binding.
        result = discover_source_hdl(
            source_root, top=top, sources=sources.get("rtl_files", []),
            overrides=raw.get("source_sets", {}).get("language_overrides", {}),
            original_sources=sources.get("source_files"),
            generated=raw.get("preparation", {}).get("generator") is not None,
        )
        if source_revision_verified:
            result.update(discover_licenses(
                source_root, None, result, fallback_sources=sources,
                fallback_overrides=raw.get("source_sets", {}).get("language_overrides", {}),
                source_revision=prepared_revision,
            ))
    if not source_revision_verified:
        result["hdl_evidence"]["reason"] = "prepared_source_revision_unverified"
        result.update({
            "main_license": None, "other_licenses": [], "license_status": "unresolved",
            "license_evidence": {"reason": "prepared_source_revision_unverified"},
        })
    return result


def capture_frontend(frontend: Path, workdir: Path) -> Path:
    """Make a launcher that records the argv it passes to the chosen frontend."""
    script = Path(__file__).resolve().parents[1] / "_frontend_capture.py"
    command = shlex.join([sys.executable, str(script), str(frontend),
                          str(workdir / "frontend_argv.jsonl")])
    launcher = workdir / frontend.name
    launcher.write_text(f'#!/bin/sh\nexec {command} "$@"\n', encoding="utf-8")
    launcher.chmod(0o755)
    return launcher


def frontend_invocations(workdir: Path) -> list[dict[str, Any]]:
    path = workdir / "frontend_argv.jsonl"
    if not path.is_file():
        return []
    calls = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            calls.append(json.loads(line))
        except json.JSONDecodeError:
            # A killed launcher may leave a partial record.
            continue
    return calls
