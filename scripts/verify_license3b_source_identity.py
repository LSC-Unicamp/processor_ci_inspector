#!/usr/bin/env python3
"""Compare the LICENSE-3B survey inputs with the evaluated RV-Bench tree."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import subprocess
from pathlib import Path


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def head(path: Path) -> str:
    return subprocess.run(
        ["git", "-C", str(path), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True, timeout=30,
    ).stdout.strip()


def verify(survey: Path, current: Path, audit: Path) -> dict[str, object]:
    survey_configs = survey / "config" / "cores"
    current_configs = current / "config" / "cores"
    survey_evidence = survey / "work" / "_surveys" / "v1.3.1-checked-container" / "cores"
    survey_sources = survey_evidence
    current_sources = current / "cores"
    rows = list(csv.DictReader(audit.open(encoding="utf-8", newline="")))
    if len(rows) != 202:
        raise ValueError(f"expected 202 audit rows, found {len(rows)}")

    config_names = {p.name for p in survey_configs.glob("*.json")}
    if config_names != {p.name for p in current_configs.glob("*.json")}:
        raise ValueError("survey/current config name sets differ")
    if config_names != {f"{row['config']}.json" for row in rows}:
        raise ValueError("audit/config name sets differ")
    for name in sorted(config_names):
        if digest(survey_configs / name) != digest(current_configs / name):
            raise ValueError(f"config bytes differ: {name}")

    folders = {row["source_folder"] for row in rows}
    for folder in sorted(folders):
        if Path(folder).name != folder:
            raise ValueError(f"invalid source folder: {folder!r}")
        if head(survey_sources / folder) != head(current_sources / folder):
            raise ValueError(f"source HEAD differs: {folder}")

    supported = [row for row in rows if row["assessment"] == "supported"]
    evidence_count = 0
    for row in supported:
        for raw in row["evidence_path"].split("; "):
            surveyed_file = Path(raw.strip())
            try:
                relative = surveyed_file.relative_to(survey_evidence)
            except ValueError as exc:
                raise ValueError(f"evidence outside survey: {surveyed_file}") from exc
            if relative.parts[0] != row["source_folder"]:
                raise ValueError(f"evidence folder differs: {row['config']}")
            current_file = current_sources / relative
            if not surveyed_file.is_file() or not current_file.is_file():
                raise ValueError(f"evidence file unavailable: {row['config']} {relative}")
            if digest(surveyed_file) != digest(current_file):
                raise ValueError(f"evidence bytes differ: {row['config']} {relative}")
            evidence_count += 1

    return {
        "audit_sha256": digest(audit),
        "config_count": len(config_names),
        "source_checkout_count": len(folders),
        "supported_row_count": len(supported),
        "supported_evidence_file_count": evidence_count,
        "result": "byte_identical_configs_and_cited_evidence; identical_source_HEADs",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--survey", type=Path, required=True)
    parser.add_argument("--current", type=Path, required=True)
    parser.add_argument("--audit", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify(args.survey, args.current, args.audit), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
