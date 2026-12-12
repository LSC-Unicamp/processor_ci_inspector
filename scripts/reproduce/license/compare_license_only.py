#!/usr/bin/env python3
"""Read-only, pinned legacy versus neutral License comparison for LICENSE-3B.

This does not prepare sources, run a simulator, or treat legacy license_types
as a main-license expression. The flat-config projection is recorded in each
row so it cannot be mistaken for a resolved neutral core-config/v1 job.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from src.hdl_discovery import discover_source_hdl  # noqa: E402
from src.license import identify_license_type  # noqa: E402
from src.license_discovery import discover_licenses  # noqa: E402


def _hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), *args], check=True,
                          capture_output=True, text=True, timeout=30).stdout.strip()


def _old_types(root: Path) -> tuple[list[str], list[str]]:
    # Exact legacy filename rule and identify_license_type, with a bounded
    # subprocess wait. Legacy has no main/other distinction.
    found = subprocess.run(["find", str(root), "-type", "f", "-iname", "*LICENSE*"],
                           check=True, capture_output=True, text=True, timeout=30)
    labels: list[str] = []
    errors: list[str] = []
    for name in found.stdout.splitlines():
        path = Path(name)
        try:
            data = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            try:
                data = path.read_text(encoding="latin-1")
            except OSError as exc:
                errors.append(f"{path.relative_to(root)}: {type(exc).__name__}")
                continue
        except OSError as exc:
            errors.append(f"{path.relative_to(root)}: {type(exc).__name__}")
            continue
        labels.append(identify_license_type(data))
    return list(dict.fromkeys(labels)) if labels else ["Undetected"], errors


def _one(key: str, base: Path, references: dict[str, dict[str, str]]) -> dict:
    config_path = base / "config/cores" / f"{key}.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    folder = config["folder"]
    source = base / "cores" / folder
    row = {"config": key, "folder": folder, "config_sha256": _hash(config_path),
           "source_head": _git(source, "rev-parse", "HEAD"),
           "tracked_dirty": bool(_git(source, "status", "--porcelain", "--untracked-files=no")),
           "reference": references.get(key, {}).get("csv_license"),
           "reference_assessment": references.get(key, {}).get("assessment")}
    raw_selected = config.get("sim_files") or config["files"]
    # Legacy VHDL config may attach a library to each source; License needs
    # the declared path but does not interpret the simulator library.
    selected = [item["file"] if isinstance(item, dict) else item
                for item in raw_selected]
    original = config.get("source_files")
    row["projection"] = {"rtl_field": "sim_files" if config.get("sim_files") else "files",
                         "rtl_count": len(selected), "original_count": len(original or []),
                         "library_mapped_count": sum(isinstance(item, dict)
                                                     for item in raw_selected),
                         "top": config["top_module"], "generated": bool(config.get("pre_script"))}
    start = time.monotonic()
    try:
        old, errors = _old_types(source)
        row.update(old_types=old, old_errors=errors)
    except Exception as exc:
        row["old_error"] = f"{type(exc).__name__}: {exc}"
    row["old_seconds"] = round(time.monotonic() - start, 6)
    start = time.monotonic()
    try:
        hdl = discover_source_hdl(source, top=config["top_module"],
                                  sources=selected, overrides={}, original_sources=original,
                                  generated=bool(config.get("pre_script")))
        result = discover_licenses(source, None, hdl, fallback_sources={
            "source_files": original or [], "rtl_files": selected,
            "source_revision": row["source_head"]})
        evidence = result["license_evidence"]
        row.update(new_main=result["main_license"], new_status=result["license_status"],
                   new_other=result["other_licenses"], new_method=evidence["method"],
                   new_paths=evidence["paths"], scan_complete=evidence["scan_complete"],
                   new_unrecognized=evidence["unrecognized_paths"],
                   hdl_status=hdl["hdl_status"])
    except Exception as exc:
        row["new_error"] = f"{type(exc).__name__}: {exc}"
    row["new_seconds"] = round(time.monotonic() - start, 6)
    return row


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--audit", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--keys", nargs="*")
    args = parser.parse_args()
    base = args.base.resolve(strict=True)
    refs = {row["config"]: row for row in csv.DictReader(args.audit.open(encoding="utf-8"))}
    keys = args.keys or sorted(p.stem for p in (base / "config/cores").glob("*.json"))
    began = time.monotonic()
    rows = []
    for key in keys:
        try:
            row = _one(key, base, refs)
        except Exception as exc:
            row = {"config": key, "setup_error": f"{type(exc).__name__}: {exc}"}
        rows.append(row)
        print(f"{key}: {row.get('new_main')} {row.get('new_status')} "
              f"{row.get('new_error') or row.get('setup_error') or ''}", flush=True)
    result = {"format": "license3b-flat-projection-v1", "inspector_head": _git(ROOT, "rev-parse", "HEAD"),
              "audit_sha256": _hash(args.audit), "config_count": len(keys),
              "wall_seconds": round(time.monotonic() - began, 6),
              "new_status_counts": dict(sorted(Counter(row.get("new_status", "error")
                                                for row in rows).items())), "rows": rows}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
