#!/usr/bin/env python3
"""Bounded tracked-file notice inventory for the 11 pinned GNU null mains."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

from .audit_gnu_election import KEYS


LIMIT = 2_000_000
NOTICE = re.compile(
    r"\b(?:L?GPL|AGPL)(?:[- v.]|\d)|GNU (?:Lesser |Affero )?General Public License|"
    r"GNU\s+V?\d+(?:\.\d+)?\s+license|"
    r"SPDX-License-Identifier|or[- ]later|any later version|only version",
    re.I,
)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audit(base: Path) -> dict:
    rows = []
    for key in KEYS:
        config_path = base / "config/cores" / f"{key}.json"
        config = json.loads(config_path.read_text(encoding="utf-8"))
        root = base / "cores" / config["folder"]
        head = subprocess.check_output(
            ["git", "-C", str(root), "rev-parse", "HEAD"], text=True
        ).strip()
        tracked = subprocess.check_output(
            ["git", "-C", str(root), "ls-files", "-z"]
        ).decode().split("\0")
        scanned = 0
        skipped = []
        hits = []
        root_documents = []
        for name in filter(None, tracked):
            path = root / name
            if path.is_symlink() or not path.is_file():
                skipped.append({"path": name, "reason": "non_regular_or_symlink"})
                continue
            size = path.stat().st_size
            if size > LIMIT:
                skipped.append({"path": name, "reason": "over_2mb", "bytes": size})
                continue
            try:
                content = path.read_text(encoding="utf-8")
            except (OSError, UnicodeError):
                skipped.append({"path": name, "reason": "not_utf8_text"})
                continue
            if "\0" in content:
                skipped.append({"path": name, "reason": "binary"})
                continue
            scanned += 1
            if name.upper() in {"LICENSE", "LICENSE.MD", "COPYING", "COPYING.LESSER"}:
                root_documents.append({"path": name, "sha256": digest(path),
                                       "bytes": size})
                continue
            for line_number, line in enumerate(content.splitlines(), 1):
                if NOTICE.search(line):
                    hits.append({"path": name, "line": line_number,
                                 "text": line.strip()[:240]})
        rows.append({"config": key, "config_sha256": digest(config_path),
                     "source_head": head, "tracked_files": len(tracked) - 1,
                     "scanned_utf8_files": scanned, "skipped": skipped,
                     "root_documents": root_documents, "notice_hits": hits})
    return {"format": "license3b-gnu-tracked-notices-v1", "size_limit": LIMIT,
            "rows": rows}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.write_text(json.dumps(audit(args.base.resolve(strict=True)),
                                      indent=2, sort_keys=True) + "\n",
                           encoding="utf-8")


if __name__ == "__main__":
    main()
