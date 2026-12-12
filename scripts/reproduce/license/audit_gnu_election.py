#!/usr/bin/env python3
"""Recheck selected-source and project-README GNU election evidence only."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path


KEYS = (
    "AUK-V-Aethia", "SprintRV", "arRISCado", "nucleusrv", "phoeniX",
    "riscv-proc", "riscv-processor", "ritter-soc", "Fuxi",
    "Stardusten_riscv", "simple_riscv_cpu",
)
NOTICE = re.compile(
    r"SPDX-License-Identifier|GNU (?:Lesser )?General Public License|"
    r"\bGNU\s+V?3(?:\.0)?\s+license\b|"
    r"\b(?:L?GPL)(?:v?3(?:\.0)?|[- ]3(?:\.0)?)?\b|"
    r"\bor[- ]later\b|\blater version\b|\bonly version\b",
    re.I,
)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audit(base: Path) -> dict:
    rows = []
    for key in KEYS:
        config_path = base / "config/cores" / f"{key}.json"
        config = json.loads(config_path.read_text(encoding="utf-8"))
        root = base / "cores" / config["folder"]
        revision = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"], check=True,
            capture_output=True, text=True, timeout=30,
        ).stdout.strip()
        selected: set[Path] = set()
        for field in ("source_files", "sim_files", "files"):
            for item in config.get(field) or []:
                selected.add(Path(item["file"] if isinstance(item, dict) else item))
        selected.update(path.relative_to(root) for path in root.glob("README*")
                        if path.is_file())
        hits = []
        missing = []
        unreadable = []
        for relative in sorted(selected):
            if relative.is_absolute() or ".." in relative.parts:
                raise ValueError(f"unsafe configured path: {key}: {relative}")
            path = root / relative
            if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
                unreadable.append({"path": relative.as_posix(), "error": "unsafe_path"})
                continue
            try:
                lines = path.read_text(encoding="utf-8").splitlines()
            except FileNotFoundError:
                missing.append(relative.as_posix())
                continue
            except (OSError, UnicodeDecodeError) as exc:
                unreadable.append({"path": relative.as_posix(), "error": type(exc).__name__})
                continue
            for line_number, line in enumerate(lines, 1):
                if NOTICE.search(line):
                    hits.append({"path": relative.as_posix(), "line": line_number,
                                 "text": line.strip()[:300]})
        documents = []
        for name in ("LICENSE", "LICENSE.md", "COPYING", "COPYING.LESSER"):
            path = root / name
            if path.is_file() and not path.is_symlink():
                documents.append({"path": name, "sha256": sha(path),
                                  "bytes": path.stat().st_size})
        rows.append({"config": key, "config_sha256": sha(config_path),
                     "source_head": revision, "selected_path_count": len(selected),
                     "missing_selected_paths": missing, "unreadable_selected_paths": unreadable,
                     "notice_hits": hits, "root_documents": documents})
    return {"format": "license3b-gnu-election-recheck-v1", "rows": rows}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = audit(args.base.resolve(strict=True))
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
