#!/usr/bin/env python3
"""Compare static License and authored HDL discovery with reviewed 202-key audits.

This reads prepared checkouts only. It does not run pre_scripts, build RTL,
simulate processors, or infer legal accuracy from agreement with an audit.
"""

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

from src.static.hdl.discovery import discover_source_hdl  # noqa: E402
from src.static.license.discovery import discover_licenses  # noqa: E402


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(root), *args], check=True, capture_output=True,
        text=True, timeout=30,
    ).stdout.strip()


def load_audit(path: Path, value_field: str) -> dict[str, dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        required = {"config", value_field, "source_folder", "config_sha256",
                    "source_head", "reference_status"}
        if value_field == "csv_license":
            required.update({"original_csv_license", "assessment"})
        if not reader.fieldnames or not required <= set(reader.fieldnames):
            raise ValueError(f"{path} lacks required audit columns")
        rows = list(reader)
    keys = [row["config"] for row in rows]
    if len(rows) != 202 or len(set(keys)) != 202 or any(
        not key or "/" in key or "\\" in key or key in {".", ".."} for key in keys
    ):
        raise ValueError(f"{path} needs 202 unique safe configuration keys")
    if any(not row["source_folder"] or not row["config_sha256"] or
           not row["source_head"] or not row["reference_status"] for row in rows):
        raise ValueError(f"{path} has incomplete identity or review fields")
    return {row["config"]: row for row in rows}


def selected_paths(items: list) -> list[str]:
    return [item["file"] if isinstance(item, dict) else item for item in items]


def authored_top(config: dict) -> str:
    """Use an explicit original top without changing the elaboration top."""
    top = config.get("source_top_module")
    if top is None:
        return config["top_module"]
    if not isinstance(top, str) or not top or not config.get("source_files"):
        raise ValueError("source_top_module requires a name and authored source_files")
    return top


def classify_license(actual: str | None, reference: dict[str, str]) -> str:
    status = reference["reference_status"]
    if status == "provisional":
        return "provisional"
    if status == "unresolved_main" and actual is None:
        return "unresolved"
    if status == "no_license_identified":
        return "match" if actual is None else "unexpected_selection"
    if status not in {"source_reviewed_correction", "audit_agreement_unreviewed",
                      "unresolved_main"}:
        raise ValueError(f"unknown License reference status: {status}")
    return "match" if actual == reference["csv_license"] else (
        "unresolved" if actual is None else "discrepancy"
    )


def classify_hdl(actual: str | None, reference: dict[str, str]) -> str:
    if reference["reference_status"] not in {"confirmed", "uncertain", "unreviewed"}:
        raise ValueError(f"unknown HDL reference status: {reference['reference_status']}")
    return "match" if actual == reference["csv_hdl"] else (
        "unresolved" if actual is None else "discrepancy"
    )


def hdl_audit_value(hdl: dict, *, generated: bool) -> tuple[str | None, str]:
    """Compare direct RTL by source-set dialect, generators by authored HDL."""
    if not generated and hdl["hdl_status"] == "detected":
        return hdl["source_set_compile_dialect"], "source_set_compile_dialect"
    return hdl["main_hdl"], "main_hdl"


def collect_one(key: str, base: Path, license_ref: dict[str, str],
                hdl_ref: dict[str, str], source_cache: dict[Path, tuple[str, bool]]) -> dict:
    row = {
        "config": key,
        "license_expected": license_ref["csv_license"],
        "license_original_audit": license_ref["original_csv_license"],
        "license_reference_status": license_ref["reference_status"],
        "hdl_expected": hdl_ref["csv_hdl"],
        "hdl_reference_status": hdl_ref["reference_status"],
    }
    try:
        config_path = base / "config" / "cores" / f"{key}.json"
        config_hash = sha256(config_path)
        config = json.loads(config_path.read_text(encoding="utf-8"))
        folder = config["folder"]
        source = (base / "cores" / folder).resolve(strict=True)
        if not source.is_relative_to((base / "cores").resolve()):
            raise ValueError("source folder escapes the checkout base")
        if source not in source_cache:
            source_cache[source] = (
                git(source, "rev-parse", "HEAD"),
                bool(git(source, "status", "--porcelain", "--untracked-files=no")),
            )
        source_head, tracked_dirty = source_cache[source]
        row.update(config_sha256=config_hash, source_folder=folder,
                   source_head=source_head, tracked_dirty=tracked_dirty)
        if any((config_hash != ref["config_sha256"] or
                source_head != ref["source_head"] or
                folder != ref["source_folder"])
               for ref in (license_ref, hdl_ref)) or tracked_dirty:
            raise ValueError("config, checkout HEAD, folder, or tracked files differ from audit pins")
        selected_field = "sim_files" if config.get("sim_files") else "files"
        selected = selected_paths(config[selected_field])
        originals = config.get("source_files") or []
        source_top = authored_top(config)
        row.update(selected_field=selected_field, selected_count=len(selected),
                   simulation_top_module=config["top_module"],
                   source_top_module=source_top,
                   selected_missing=[name for name in selected if not (source / name).is_file()],
                   original_missing=[name for name in originals if not (source / name).is_file()],
                   pre_script_present=bool(config.get("pre_script")))
        hdl = discover_source_hdl(
            source, top=source_top, sources=selected,
            overrides=config.get("language_overrides", {}),
            original_sources=originals, generated=bool(config.get("pre_script")),
        )
        # Existing License selections are scoped to the simulation target.
        # An authored source top names a different provenance question.
        license_hdl = (hdl if source_top == config["top_module"] else
                       discover_source_hdl(
                           source, top=config["top_module"], sources=selected,
                           overrides=config.get("language_overrides", {}),
                           original_sources=originals,
                           generated=bool(config.get("pre_script"))))
        license_result = discover_licenses(
            source, None, license_hdl, fallback_sources={
                "source_files": originals, "rtl_files": selected,
                "source_revision": source_head,
            },
        )
        evidence = license_result["license_evidence"]
        row.update(
            main_hdl=hdl["main_hdl"], hdl_status=hdl["hdl_status"],
            top_file_language=hdl["top_file_language"],
            top_file_compile_dialect=hdl["top_file_compile_dialect"],
            source_set_compile_dialect=hdl["source_set_compile_dialect"],
            source_set_dialect_evidence=hdl["source_set_dialect_evidence"],
            hdl_source_role=hdl["hdl_evidence"].get("source_role"),
            main_license=license_result["main_license"],
            license_status=license_result["license_status"],
            license_method=evidence["method"], license_scan_complete=evidence["scan_complete"],
            license_paths=evidence["paths"],
        )
        row["hdl_compared_value"], row["hdl_comparison_basis"] = hdl_audit_value(
            hdl, generated=bool(config.get("pre_script")))
        row["hdl_comparison"] = classify_hdl(row["hdl_compared_value"], hdl_ref)
        row["license_comparison"] = classify_license(row["main_license"], license_ref)
        row["license_original_audit_match"] = (
            row["main_license"] == license_ref["original_csv_license"]
            if license_ref["assessment"] == "supported"
            else row["main_license"] is None
            if license_ref["assessment"] == "no_license_identified" else None
        )
    except Exception as exc:
        row["error"] = f"{type(exc).__name__}: {exc}"
        row["hdl_comparison"] = "error"
        row["license_comparison"] = "error"
    return row


def summarize(rows: list[dict]) -> dict:
    result = {}
    for area in ("license", "hdl"):
        counts = Counter(row[f"{area}_comparison"] for row in rows)
        matches = counts["match"]
        result[area] = {
            "counts": dict(sorted(counts.items())),
            "reference_matches": matches,
            "selected_configs": len(rows),
            "reference_agreement_majority": matches > len(rows) / 2,
        }
    result["license"]["original_audit_matches"] = sum(
        row.get("license_original_audit_match") is True for row in rows
    )
    result["license"]["source_reviewed_correction_matches"] = sum(
        row["license_reference_status"] == "source_reviewed_correction" and
        row["license_comparison"] == "match" for row in rows
    )
    result["hdl"]["independently_confirmed_matches"] = sum(
        row["hdl_reference_status"] == "confirmed" and
        row["hdl_comparison"] == "match" for row in rows
    )
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True, type=Path, help="Pinned RV-Bench root")
    parser.add_argument("--license-audit", type=Path,
                        default=ROOT / "golden_cases/license_audit_reviewed.csv")
    parser.add_argument("--hdl-audit", type=Path,
                        default=ROOT / "golden_cases/hdl_audit_reviewed.csv")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--keys", nargs="+", help="Optional unique published keys")
    args = parser.parse_args(argv)
    logging.disable(logging.WARNING)
    base = args.base.resolve(strict=True)
    license_audit = load_audit(args.license_audit, "csv_license")
    hdl_audit = load_audit(args.hdl_audit, "csv_hdl")
    if license_audit.keys() != hdl_audit.keys():
        parser.error("License and HDL audits must have identical 202-key sets")
    keys = args.keys or sorted(license_audit)
    if len(keys) != len(set(keys)) or any(key not in license_audit for key in keys):
        parser.error("selected keys must be unique published keys")
    began = time.monotonic()
    source_cache: dict[Path, tuple[str, bool]] = {}
    rows = [collect_one(key, base, license_audit[key], hdl_audit[key], source_cache)
            for key in keys]
    summary = summarize(rows)
    report = {
        "format": "inspector-static-audit-comparison-v1",
        "scope": "flat-config static projection; no preparation, HDL build, or simulation",
        "inspector_head": git(ROOT, "rev-parse", "HEAD"),
        "rvbench_head": git(base, "rev-parse", "HEAD"),
        "license_audit_sha256": sha256(args.license_audit),
        "hdl_audit_sha256": sha256(args.hdl_audit),
        "wall_seconds": round(time.monotonic() - began, 6),
        "summary": summary,
        "rows": rows,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n",
                           encoding="utf-8")
    print(json.dumps(summary, indent=2, sort_keys=True))
    return int(any(row.get("error") for row in rows) or
               not all(summary[area]["reference_agreement_majority"]
                       for area in ("license", "hdl")))


if __name__ == "__main__":
    raise SystemExit(main())
