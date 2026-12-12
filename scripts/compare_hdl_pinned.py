#!/usr/bin/env python3
"""Read-only, pinned flat-config HDL comparison for the HDL-4B evaluation."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import logging
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.hdl_discovery import discover_source_hdl  # noqa: E402
from src.language import identify_language  # noqa: E402

CONFIRMED = {
    "ibex": ("4bd90ca5fcb2b824fa41ce89616d113f8dcf261daa4e0c873edca06c55b12216",
             "19592a1fc7ba7e85427906cd4d86b8356b91a45d"),
    "picorv32": ("5d1ebde8a445dccafb619c42a8c10780b9bbcf96d79c13728da13091216d50d1",
                 "87c89acc18994c8cf9a2311e871818e87d304568"),
    "VexRiscv": ("0b93b78d9e513a3dc690a4b1ab4616cf1e240725966b4d42f13a3f72b9c05ce6",
                 "2130484fe93c04edc0f17a4991108fdef9db89b3"),
    "flute_minimal": ("f3aded331b2c50ed495e07c14890e52d75c651743706c7e7b5e2e2b752449830",
                      "9b2b056527429e509c719c417a588b3ea594949b"),
    "F03x": ("35a38a22094b2b1afae40c0203d4d2bb8cdce721ffe8f63e416e5163f8ec436f",
             "c8d82f8b97530aabd5bd11cbb5dc4f0a9dee8a81"),
}
UNCERTAIN = {"Anfield", "Aquila", "Iguana", "Minimax", "OpenXuantie_C906",
             "PulseRain_RISCV_MCU", "RISCV-RV32IM-AXI4-Lite-SoC", "T-Head_E902",
             "T-Head_E906", "championnan_RISCV", "cva6", "e203_hbirdv2",
             "hdu-riscv32", "openc910", "riscv-simple", "riscv_pipeline",
             "simodense", "soft_riscv", "starsea_riscv", "tinyriscv"}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), *args], check=True,
                          capture_output=True, text=True, timeout=30).stdout.strip()


def selected_paths(items: list) -> list[str]:
    return [item["file"] if isinstance(item, dict) else item for item in items]


def one(key: str, base: Path, audit: dict, reference: dict) -> dict:
    start = time.monotonic()
    row: dict = {"config": key, "audit": audit.get(key), "reference": reference.get(key),
                 "reference_assessment": "uncertain" if key in UNCERTAIN else "unreviewed"}
    try:
        config_path = base / "config/cores" / f"{key}.json"
        config = json.loads(config_path.read_text(encoding="utf-8"))
        source = base / "cores" / config["folder"]
        selected_field = "sim_files" if config.get("sim_files") else "files"
        selected = selected_paths(config[selected_field])
        originals = config.get("source_files")
        source_head = git(source, "rev-parse", "HEAD")
        row.update(config_sha256=sha(config_path), source_folder=config["folder"],
                   source_head=source_head,
                   tracked_dirty=bool(git(source, "status", "--porcelain", "--untracked-files=no")),
                   projection={"rtl_field": selected_field, "rtl_files": selected,
                               "original_files": originals, "top": config.get("top_module"),
                               "source_top": config.get("source_top_module",
                                                        config.get("top_module")),
                               "pre_script_present": bool(config.get("pre_script")),
                               "library_mapped_count": sum(isinstance(x, dict)
                                                           for x in config[selected_field])})
        if (key in CONFIRMED and (row["config_sha256"], source_head) == CONFIRMED[key]
                and not row["tracked_dirty"]):
            row["reference_assessment"] = "confirmed"
        row["selected_missing"] = [p for p in selected if not (source / p).is_file()]
        row["original_missing"] = [p for p in originals or [] if not (source / p).is_file()]
        row["availability"] = ("checkout_changed" if row["tracked_dirty"] else
                               "original_missing" if row["original_missing"] else
                               "generated_rtl_missing" if config.get("pre_script") and row["selected_missing"] else
                               "selected_missing" if row["selected_missing"] else "available")
        detect_start = time.monotonic()
        try:
            result = discover_source_hdl(source, top=config.get("source_top_module",
                                                                config.get("top_module")),
                                         sources=selected, overrides=config.get("language_overrides", {}),
                                         original_sources=originals,
                                         generated=bool(config.get("pre_script")))
            row.update(main_hdl=result["main_hdl"], hdl_status=result["hdl_status"],
                       other_hdls=result["other_hdls"], simulation_hdls=result["simulation_hdls"],
                       generated_rtl=result["generated_rtl"], hdl_evidence=result["hdl_evidence"])
        except Exception as exc:
            row["new_error"] = f"{type(exc).__name__}: {exc}"
        row["new_seconds"] = round(time.monotonic() - detect_start, 6)
        old_start = time.monotonic()
        try:
            # The legacy function reads `files`, even when the static projection
            # uses `sim_files`; its behavior is retained verbatim.
            row["legacy_language"] = identify_language(str(source), config)
        except Exception as exc:
            row["legacy_error"] = f"{type(exc).__name__}: {exc}"
        row["legacy_seconds"] = round(time.monotonic() - old_start, 6)
    except Exception as exc:
        row["setup_error"] = f"{type(exc).__name__}: {exc}"
    row["total_seconds"] = round(time.monotonic() - start, 6)
    return row


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--audit", type=Path, required=True)
    parser.add_argument("--reference", type=Path, default=ROOT / "references/expected_filters.csv")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--keys", nargs="*")
    args = parser.parse_args()
    logging.disable(logging.WARNING)
    base = args.base.resolve(strict=True)
    audit_rows = {r["config"]: {"hdl": r["csv_hdl"], "assessment": r["assessment"]}
                  for r in csv.DictReader(args.audit.open(encoding="utf-8"))}
    reference_rows = {r["config"]: r["hdl"]
                      for r in csv.DictReader(args.reference.open(encoding="utf-8"))}
    published = sorted(reference_rows)
    if len(published) != 202 or len(set(published)) != 202:
        raise ValueError("expected 202 unique published config keys")
    keys = args.keys or published
    if len(keys) != len(set(keys)) or any(k not in reference_rows for k in keys):
        raise ValueError("keys must be unique published configuration keys")
    began = time.monotonic()
    rows = [one(k, base, audit_rows, reference_rows) for k in keys]
    result = {"format": "hdl4b-flat-projection-v1", "inspector_head": git(ROOT, "rev-parse", "HEAD"),
              "rvbench_root": str(base), "rvbench_head": git(base, "rev-parse", "HEAD"),
              "audit_sha256": sha(args.audit), "reference_sha256": sha(args.reference),
              "published_keys": len(published), "selected_keys": len(keys),
              "wall_seconds": round(time.monotonic() - began, 6),
              "availability_counts": dict(sorted(Counter(r.get("availability", "setup_error")
                                                       for r in rows).items())),
              "status_counts": dict(sorted(Counter(r.get("hdl_status", "error")
                                                 for r in rows).items())), "rows": rows}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, separators=(",", ":"), sort_keys=True) + "\n",
                           encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("published_keys", "selected_keys", "wall_seconds",
                                               "availability_counts", "status_counts")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
