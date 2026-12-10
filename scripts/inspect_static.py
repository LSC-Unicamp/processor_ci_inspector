#!/usr/bin/env python3
"""Save one neutral-core static characterization for CSV comparison."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.hdl_discovery import discover_direct_hdl  # noqa: E402
from src.license_discovery import discover_licenses  # noqa: E402
from src.neutral_input import load_inspector_inputs  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--source-revision", required=True)
    parser.add_argument("--frontend", required=True)
    parser.add_argument("--frontend-version", required=True)
    parser.add_argument("--reports-dir", type=Path, required=True)
    args = parser.parse_args(argv)

    inputs = load_inspector_inputs(
        args.config, source_root=args.source_root,
        source_revision=args.source_revision, frontend=args.frontend,
        frontend_version=args.frontend_version, defaults={},
    )
    result = discover_direct_hdl(inputs, args.source_root)
    result.update(discover_licenses(args.source_root, inputs, result))
    result["hdl_evidence"]["effective_job_digest"] = inputs.job.digest
    config_key = inputs.raw["config_key"]
    target_dir = args.reports_dir / config_key
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / f"{config_key}_labels.json"
    with target.open("x", encoding="utf-8") as handle:
        json.dump({config_key: result}, handle, indent=2, sort_keys=True)
        handle.write("\n")
    print(f"{config_key}: HDL {result['hdl_status']} ({result['main_hdl']}), "
          f"license {result['license_status']} ({result['main_license']}); {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
