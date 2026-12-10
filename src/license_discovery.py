"""Bounded, offline licensing evidence for one configured processor."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import TYPE_CHECKING, Any

from license_expression import ExpressionError, get_spdx_licensing
from licenseclassifier import identify_license

if TYPE_CHECKING:
    from .neutral_input import InspectorInputs


_DOC_NAME = re.compile(r"^(?:license|licence|copying|copyright|notice|unlicense)(?:[._-].*)?$", re.I)
_SPDX = re.compile(r"SPDX-License-Identifier:\s*([^\r\n]+)", re.I)
_PRUNED = {".git", ".cache", "__pycache__", "build", "sim_build", "node_modules"}
_MAX_DOCS = 256
_MAX_BYTES = 1024 * 1024


def _documents(root: Path) -> tuple[list[Path], bool]:
    found: list[Path] = []
    complete = True
    for directory, folders, files in os.walk(root, followlinks=False):
        if any((Path(directory) / name).is_symlink() for name in folders):
            complete = False
        folders[:] = sorted(name for name in folders
                            if name not in _PRUNED and not (Path(directory) / name).is_symlink())
        for name in sorted(files):
            path = Path(directory) / name
            if _DOC_NAME.match(name) and path.is_symlink():
                complete = False
            elif _DOC_NAME.match(name):
                if len(found) == _MAX_DOCS:
                    complete = False
                    return found, complete
                found.append(path)
    return found, complete


def _document_ids(path: Path) -> list[str] | None:
    try:
        if path.stat().st_size > _MAX_BYTES:
            return None
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None
    return sorted({match.id for match in identify_license(text)})


def _top_expression(root: Path, top_path: str | None) -> tuple[str | None, bool]:
    if not top_path:
        return None, False
    try:
        path = (root / top_path).resolve(strict=True)
        if not path.is_relative_to(root) or path.stat().st_size > _MAX_BYTES:
            return None, True
        # SPDX declarations are conventionally in the source header.
        header = path.read_bytes()[:16384].decode("utf-8")
    except (OSError, UnicodeError):
        return None, True
    declarations = _SPDX.findall("\n".join(header.splitlines()[:100]))
    expressions = []
    licensing = get_spdx_licensing()
    for declaration in declarations:
        candidate = declaration.strip().removesuffix("*/").strip()
        try:
            expressions.append(str(licensing.parse(candidate, validate=True, strict=True)))
        except ExpressionError:
            return None, True
    unique = set(expressions)
    if len(unique) > 1:
        return None, True
    return next(iter(unique), None), False


def discover_licenses(
    source_root: str | Path, inputs: InspectorInputs | None,
    hdl_result: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Select a scoped main license; preserve other repository evidence.

    Exact source-header SPDX declarations are stronger than directory/root
    license documents. Other files are an inventory, never a legal attribution.
    """
    root = Path(source_root).resolve(strict=True)
    top_path = None
    if hdl_result and hdl_result.get("hdl_status") == "detected":
        hdl_evidence = hdl_result.get("hdl_evidence", {})
        paths = hdl_evidence.get("paths", [])
        if hdl_evidence.get("method") == "top_declaration" and len(paths) == 1:
            top_path = paths[0]
    top_expression, top_ambiguous = _top_expression(root, top_path)
    docs, complete = _documents(root)
    by_path: dict[str, list[str]] = {}
    unreadable: list[str] = []
    for path in docs:
        relative = path.relative_to(root).as_posix()
        ids = _document_ids(path)
        if ids is None:
            unreadable.append(relative)
            complete = False
        elif ids:
            by_path[relative] = ids

    # A component document on the top-source ancestor chain takes precedence
    # over a repository-wide document. Same-tier conflict remains ambiguous.
    scoped_paths: list[str] = []
    if top_path:
        parent = Path(top_path).parent
        while str(parent) != ".":
            matches = [name for name in by_path if Path(name).parent == parent]
            if matches:
                scoped_paths = matches
                break
            parent = parent.parent
    if not scoped_paths:
        scoped_paths = [name for name in by_path if Path(name).parent == Path(".")]
    scoped = sorted({id for path in scoped_paths for id in by_path[path]})
    main = top_expression
    method = "top_source_spdx" if main else "none"
    status = "detected" if main else "undetected"
    if not main and top_ambiguous:
        status, method = "ambiguous", "invalid_or_conflicting_top_spdx"
    elif not main and len(scoped) == 1:
        main, status = scoped[0], "inferred"
        method = "component_license_document" if scoped_paths[0].count("/") else "root_license_document"
    elif not main and len(scoped) > 1:
        status, method = "ambiguous", "conflicting_scoped_documents"
    elif not main and docs:
        status = "unrecognized"
    other = sorted(({id for ids in by_path.values() for id in ids} |
                    ({top_expression} if top_expression else set())) - ({main} if main else set()))
    return {"main_license": main, "other_licenses": other,
            "license_status": status,
            "license_evidence": {"method": method,
                                 "paths": ([top_path] if top_expression else scoped_paths),
                                 "scope": "processor" if top_path else "repository",
                                 "scan_complete": complete,
                                 "unreadable_paths": unreadable}}
