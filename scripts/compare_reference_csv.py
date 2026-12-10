#!/usr/bin/env python3
"""Compare saved Inspector labels with reviewed, configuration-keyed CSV values.

This is a read-only report evaluator. It never runs Inspector, reads processor
sources, or changes the reference. Empty CSV cells are unreviewed expectations.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
MISSING = object()
UNKNOWN = {"undetected", "unknown", "unresolved", "inconclusive", "not_tested"}

# These are report paths, not configuration-schema paths. Update a path when a
# module's result schema is finalized; new CSV columns may also use --field-map.
FIELD_SPECS: dict[str, dict[str, Any]] = {
    "license": {"paths": ["main_license"], "kind": "license"},
    "hdl": {"paths": ["main_hdl", "language"], "kind": "hdl"},
    "xlen": {"paths": ["gpr.xlen", "bits"], "kind": "integer"},
    "datapath_organization": {
        "paths": ["datapath.type", "datapath.execution_model"],
        "kind": "datapath",
    },
    "superscalar": {"paths": ["superscalar"], "kind": "boolean"},
    "gpr_layout": {"paths": ["gpr.layout", "regfile.layout"], "kind": "text"},
    "gpr_register_count": {
        "paths": ["gpr.architectural_register_count", "regfile.architectural_register_count"],
        "kind": "integer",
    },
    "regfile_write_topology": {
        "paths": ["regfile_interface.physical_interface.topology", "physical_interface.topology"],
        "kind": "text",
    },
    "temporal_pipeline_depth": {
        "paths": ["datapath.temporal_pipeline_depth"], "kind": "integer"
    },
    "forwarding_present": {"paths": ["forwarding.present"], "kind": "boolean"},
    "forwarding_types": {"paths": ["forwarding.types"], "kind": "confirmed_types"},
    "isa_claim": {"paths": ["isa.discovered_march", "discovered_march"], "kind": "text"},
}
KINDS = {"text", "license", "hdl", "integer", "boolean", "datapath", "confirmed_types"}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_references(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        fields = reader.fieldnames or []
        if not fields or fields[0] != "config" or len(fields) != len(set(fields)):
            raise ValueError("reference CSV needs a unique first 'config' column")
        rows = list(reader)
    names = [row.get("config", "").strip() for row in rows]
    if not rows or any(not name or "/" in name or "\\" in name or name in {".", ".."}
                       for name in names) or len(names) != len(set(names)):
        raise ValueError("reference CSV needs unique, safe configuration keys")
    if any(None in row for row in rows):
        raise ValueError("reference CSV contains more cells than its header")
    return fields[1:], rows


def load_field_specs(path: Path | None, columns: list[str]) -> dict[str, dict[str, Any]]:
    specs = {name: dict(spec) for name, spec in FIELD_SPECS.items()}
    if path is not None:
        extra = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(extra, dict):
            raise ValueError("field map must be a JSON object")
        for name, spec in extra.items():
            if not isinstance(name, str) or not isinstance(spec, dict):
                raise ValueError("field map entries must be objects keyed by column name")
            paths, kind = spec.get("paths"), spec.get("kind")
            if (not isinstance(paths, list) or not paths or
                any(not isinstance(p, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.]*", p)
                    for p in paths) or kind not in KINDS):
                raise ValueError(f"invalid field map entry: {name}")
            specs[name] = {"paths": paths, "kind": kind}
    unknown = set(columns) - set(specs)
    if unknown:
        raise ValueError(f"CSV columns lack report mappings: {', '.join(sorted(unknown))}")
    return specs


def read_labels(path: Path, config: str) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("labels report must be a JSON object")
    if config in data and isinstance(data[config], dict):
        return data[config]
    # Support a standalone one-core report without accepting the wrong core.
    if data.get("config_key") == config or data.get("core") == config:
        return data
    raise ValueError(f"report does not contain labels for {config}")


def at_path(data: dict[str, Any], path: str) -> Any:
    value: Any = data
    for part in path.split("."):
        if not isinstance(value, dict) or part not in value:
            return MISSING
        value = value[part]
    return value


def observed(data: dict[str, Any], column: str, spec: dict[str, Any]) -> tuple[Any, str | None]:
    for path in spec["paths"]:
        value = at_path(data, path)
        if value is not MISSING:
            return value, path
    if column == "datapath_organization":
        pipeline = data.get("pipeline", MISSING)
        multicycle = data.get("multicycle", MISSING)
        if isinstance(pipeline, dict) or pipeline is True:
            return "pipelined", "pipeline+multicycle (legacy)"
        if pipeline is False and multicycle is True:
            return "multicycle", "pipeline+multicycle (legacy)"
        if pipeline is False and multicycle is False:
            return "single_cycle", "pipeline+multicycle (legacy)"
    return MISSING, None


def normalized(value: Any, kind: str) -> Any:
    if value is MISSING or value is None:
        return MISSING
    if isinstance(value, str) and value.strip().casefold() in UNKNOWN | {""}:
        return MISSING
    if kind == "boolean":
        if isinstance(value, bool):
            return value
        if isinstance(value, str) and value.strip().lower() in {"true", "false"}:
            return value.strip().lower() == "true"
        raise ValueError("expected a boolean")
    if kind == "integer":
        if isinstance(value, int) and not isinstance(value, bool):
            return value
        if isinstance(value, str) and re.fullmatch(r"[0-9]+", value.strip()):
            return int(value.strip())
        raise ValueError("expected a nonnegative integer")
    if kind == "confirmed_types":
        if isinstance(value, str):
            try:
                value = json.loads(value)
            except json.JSONDecodeError as exc:
                raise ValueError("expected a JSON list of confirmed forwarding types") from exc
        if isinstance(value, dict):
            value = [key for key, state in value.items() if state == "confirmed"]
        if not isinstance(value, list) or any(not isinstance(x, str) for x in value):
            raise ValueError("expected a list of forwarding types")
        return sorted(set(value))
    if not isinstance(value, str):
        raise ValueError("expected text")
    result = value.strip().casefold().replace("-", "_")
    if kind == "hdl":
        aliases = {"chisel": "scala (chisel)", "amaranth": "python (amaranth)",
                   "bsv": "bluespec"}
        result = aliases.get(result, result)
    if kind == "license":
        result = {"apache 2.0": "apache_2.0", "bsd 3_clause": "bsd_3_clause"}.get(result, result)
    return result


def compare_field(expected: str, actual: Any, column: str, spec: dict[str, Any],
                  path: str | None) -> dict[str, Any]:
    if not expected.strip():
        return {"status": "unreviewed"}
    if expected.strip().casefold() in {"n/a", "not_applicable"}:
        return {"status": "not_applicable"}
    try:
        left = normalized(expected, spec["kind"])
    except ValueError as exc:
        return {"status": "invalid_reference", "expected": expected, "reason": str(exc)}
    try:
        right = normalized(actual, spec["kind"])
    except ValueError as exc:
        return {"status": "invalid_report_value", "expected": expected,
                "actual": actual, "report_path": path, "reason": str(exc)}
    if right is MISSING:
        return {"status": "unavailable", "expected": expected,
                "reason": "missing or unresolved Inspector result"}
    return {"status": "match" if left == right else "discrepancy",
            "expected": expected, "actual": actual, "report_path": path}


def evaluate(expected_path: Path, reports_dir: Path, *, field_map: Path | None = None,
             configs: set[str] | None = None) -> dict[str, Any]:
    columns, rows = load_references(expected_path)
    specs = load_field_specs(field_map, columns)
    known = {row["config"].strip() for row in rows}
    if configs is not None and configs - known:
        raise ValueError(f"unknown configuration keys: {', '.join(sorted(configs - known))}")
    selected = [row for row in rows if configs is None or row["config"].strip() in configs]
    results: list[dict[str, Any]] = []
    field_counts: Counter[str] = Counter()
    config_counts: Counter[str] = Counter()
    for row in selected:
        config = row["config"].strip()
        path = reports_dir / config / f"{config}_labels.json"
        item: dict[str, Any] = {"config": config, "report": str(path), "fields": {}}
        if not path.is_file():
            item["status"] = "missing_report"
            config_counts["missing_report"] += 1
            results.append(item)
            continue
        try:
            data = read_labels(path, config)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            item.update(status="invalid_report", reason=str(exc))
            config_counts["invalid_report"] += 1
            results.append(item)
            continue
        item["report_sha256"] = sha256(path)
        for column in columns:
            value, field_path = observed(data, column, specs[column])
            result = compare_field(row[column] or "", value, column, specs[column], field_path)
            item["fields"][column] = result
            field_counts[result["status"]] += 1
        states = {v["status"] for v in item["fields"].values()}
        if states & {"discrepancy", "invalid_reference", "invalid_report_value"}:
            item["status"] = "discrepancy"
        elif "unavailable" in states:
            item["status"] = "partial"
        elif "match" in states:
            item["status"] = "matched"
        else:
            item["status"] = "unreviewed"
        config_counts[item["status"]] += 1
        results.append(item)
    revision = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT,
                              capture_output=True, text=True, check=False)
    return {"kind": "inspector-reference-comparison", "schema_version": "1.0",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "inspector_revision": revision.stdout.strip() if revision.returncode == 0 else None,
            "reference_csv": str(expected_path), "reference_sha256": sha256(expected_path),
            "field_map": str(field_map) if field_map else "built_in",
            "reports_dir": str(reports_dir),
            "summary": {"selected_configs": len(selected), "reports_found": len(selected) -
                        config_counts["missing_report"] - config_counts["invalid_report"],
                        "config_outcomes": dict(config_counts),
                        "field_outcomes": dict(field_counts)},
            "results": results}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-csv", type=Path, default=ROOT / "references" / "expected_filters.csv")
    parser.add_argument("--reports-dir", type=Path, required=True)
    parser.add_argument("--field-map", type=Path, help="Optional JSON mapping for new CSV result fields")
    parser.add_argument("--configs", nargs="+", help="Compare only these configuration keys")
    parser.add_argument("--json-report", type=Path, help="Write full machine-readable comparison")
    parser.add_argument("--fail-on-discrepancy", action="store_true")
    args = parser.parse_args(argv)
    try:
        report = evaluate(args.expected_csv, args.reports_dir, field_map=args.field_map,
                          configs=set(args.configs) if args.configs else None)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        parser.error(str(exc))
    summary = report["summary"]
    fields = summary["field_outcomes"]
    print(f"{summary['reports_found']}/{summary['selected_configs']} reports; "
          f"fields: {fields.get('match', 0)} match, {fields.get('discrepancy', 0)} "
          f"discrepancy, {fields.get('unavailable', 0)} unavailable, "
          f"{fields.get('unreviewed', 0)} unreviewed")
    for item in report["results"]:
        if item["status"] in {"discrepancy", "missing_report", "invalid_report"}:
            print(f"{item['config']}: {item['status']}")
    if args.json_report:
        args.json_report.parent.mkdir(parents=True, exist_ok=True)
        args.json_report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n",
                                    encoding="utf-8")
    # A reviewed expected value that Inspector did not produce is an incomplete
    # detection, even if every value it did produce agrees with the reference.
    bad = {"discrepancy", "partial", "invalid_report", "missing_report"}
    return int(args.fail_on_discrepancy and any(x["status"] in bad for x in report["results"]))


if __name__ == "__main__":
    raise SystemExit(main())
