"""Bounded, offline licensing evidence for one configured processor."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import TYPE_CHECKING, Any

from licenseclassifier import identify_license

if __package__:
    from .license_headers import SourceHeader, read_source_header
else:
    from license_headers import SourceHeader, read_source_header

if TYPE_CHECKING:
    from .neutral_input import InspectorInputs


_DOC_NAME = re.compile(r"^(?:license|licence|copying|copyright|notice|unlicense)(?:[._-].*)?$", re.I)
_PRUNED = {".git", ".cache", "__pycache__", "build", "sim_build", "node_modules"}
_MAX_DOCS = 256
_MAX_BYTES = 1024 * 1024
_MAX_SOURCE_PATHS = 512
_MAX_EVIDENCE_PATHS = 16
_MAX_EVIDENCE_EXPRESSIONS = 64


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


def _source_headers(
    root: Path, sources: dict[str, Any], top_path: str | None, overrides: dict[str, str],
) -> tuple[SourceHeader | None, dict[str, Any], set[str]]:
    roles: dict[str, set[str]] = {}
    for field, role in (("source_files", "authored_original"), ("rtl_files", "simulation")):
        for path in sources.get(field) or []:
            roles.setdefault(Path(path).as_posix(), set()).add(role)
    # Reserve a slot for processor evidence before scanning the inventory.
    if top_path:
        roles.setdefault(top_path, set()).add("processor_top")
    paths = sorted(path for path in roles if path != top_path)
    if top_path:
        paths.insert(0, top_path)
    overrides = {Path(path).as_posix(): language for path, language in overrides.items()}
    top_header = None
    scanned = 0
    invalid = []
    unreadable = {}
    examples: dict[str, list[str]] = {}
    expression_roles: dict[str, set[str]] = {}
    for path in paths[:_MAX_SOURCE_PATHS]:
        header = read_source_header(root, path, overrides.get(path))
        if header is None:
            continue
        scanned += 1
        if path == top_path:
            top_header = header
        if header.invalid:
            invalid.append(path)
        if header.read_error:
            unreadable[path] = header.read_error
        for expression in header.expressions:
            examples.setdefault(expression, []).append(path)
            expression_roles.setdefault(expression, set()).update(roles[path])
    expressions = [
        {"expression": expression, "paths": sorted(examples[expression])[:_MAX_EVIDENCE_PATHS],
         "path_count": len(examples[expression]), "source_roles": sorted(expression_roles[expression])}
        for expression in sorted(examples)[:_MAX_EVIDENCE_EXPRESSIONS]
    ]
    evidence = {
        "scanned_count": scanned,
        "expression_count": len(examples),
        "expressions": expressions,
        "invalid_paths": sorted(invalid)[:_MAX_EVIDENCE_PATHS],
        "invalid_path_count": len(invalid),
        "read_errors": dict(sorted(unreadable.items())[:_MAX_EVIDENCE_PATHS]),
        "read_error_count": len(unreadable),
        "skipped_path_count": max(0, len(paths) - _MAX_SOURCE_PATHS),
    }
    return top_header, evidence, set(examples)


def discover_licenses(
    source_root: str | Path, inputs: InspectorInputs | None,
    hdl_result: dict[str, Any] | None = None,
    *,
    fallback_sources: dict[str, Any] | None = None,
    fallback_overrides: dict[str, str] | None = None,
    source_revision: str | None = None,
) -> dict[str, Any]:
    """Select a scoped main license; preserve other repository evidence.

    Exact source-header SPDX declarations are stronger than directory/root
    license documents. Other files are an inventory, never a legal attribution.
    """
    root = Path(source_root).resolve(strict=True)
    sources = inputs.raw if inputs is not None else (fallback_sources or {})
    overrides = inputs.language_overrides if inputs is not None else (fallback_overrides or {})
    revision = sources.get("source_revision", source_revision)
    top_path = None
    if hdl_result and hdl_result.get("hdl_status") == "detected":
        hdl_evidence = hdl_result.get("hdl_evidence", {})
        paths = hdl_evidence.get("paths", [])
        if hdl_evidence.get("method") == "top_declaration" and len(paths) == 1:
            top_path = Path(paths[0]).as_posix()
    top_header, header_evidence, header_expressions = _source_headers(root, sources, top_path, overrides)
    top_expression = None
    top_ambiguous = False
    if top_header:
        # A truncated or undecodable header can hide a later conflicting tag.
        # Keep known expressions in the inventory without promoting one to main.
        top_ambiguous = (top_header.invalid or len(top_header.expressions) > 1
                         or bool(top_header.expressions and top_header.read_error))
        if not top_ambiguous and top_header.expressions:
            top_expression = top_header.expressions[0]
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
    other = sorted(({id for ids in by_path.values() for id in ids} | header_expressions)
                   - ({main} if main else set()))
    evidence_paths = [top_path] if top_expression or top_ambiguous else scoped_paths
    processor_scope = top_expression or top_ambiguous or any(
        Path(path).parent != Path(".") for path in scoped_paths
    )
    evidence = {"method": method,
                "paths": evidence_paths,
                "scope": "processor" if processor_scope else "repository",
                "scan_complete": complete and not (header_evidence["read_error_count"]
                                                    or header_evidence["skipped_path_count"]),
                "unreadable_paths": unreadable,
                "source_headers": header_evidence}
    if top_ambiguous:
        evidence["main_candidates"] = sorted(top_header.expressions)
    if revision is not None:
        evidence["source_revision"] = revision
    return {"main_license": main, "other_licenses": other,
            "license_status": status,
            "license_evidence": evidence}
