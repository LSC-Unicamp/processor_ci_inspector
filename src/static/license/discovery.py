"""Bounded, offline licensing evidence for one configured processor."""

from __future__ import annotations

import os
import re
from gzip import decompress
from hashlib import sha256
from itertools import product
from pathlib import Path
from typing import TYPE_CHECKING, Any
from zlib import error as ZlibError

from licenseclassifier import identify_license
from license_expression import ExpressionError, get_spdx_licensing

if __package__:
    from .headers import (SourceHeader, _SUFFIXES, read_apache_notice,
                                  read_pinned_top_notice, read_source_header)
else:
    from license_headers import (SourceHeader, _SUFFIXES, read_apache_notice,
                                 read_pinned_top_notice, read_source_header)

if TYPE_CHECKING:
    from ...input.neutral_input import InspectorInputs


_DOC_NAME = re.compile(r"^(?:license|licence|copying|copyright|notice|unlicense)(?:[._-].*)?$", re.I)
_SOURCE_ROOT = Path(__file__).resolve().parents[2]
_PRUNED = {".git", ".cache", "__pycache__", "build", "sim_build", "node_modules"}
_MAX_DOCS = 256
_MAX_BYTES = 1024 * 1024
_MAX_SOURCE_PATHS = 512
_MAX_REPO_SOURCE_PATHS = 512
_MAX_REPO_VISIT_ENTRIES = 4096
_MAX_EVIDENCE_PATHS = 16
_MAX_EVIDENCE_EXPRESSIONS = 64
_REPO_ROLE = "repository_unconfigured"
_README_NAMES = ("README.md", "README.markdown", "README.rst", "README.txt", "README")
_MAX_README_BYTES = 64 * 1024
_MAX_README_LINES = 400
_MAX_README_PATHS = 16
_README_HEADING = re.compile(r"^\s{0,3}#{1,6}\s+(licen[cs]e|copyright|legal)(?:\s|$)", re.I)
_README_RST_HEADING = re.compile(r"^\s*(licen[cs]e|copyright|legal)\s*$", re.I)
_README_NOTICE = re.compile(
    r"^\s*(?:SPDX-License-Identifier\s*:|Licen[cs]e\s*:|"
    r"(?:this (?:project|repository|software|code)|the (?:project|repository|software|code))\s+"
    r"(?:is\s+)?licen[cs]ed under\s+(?:the\s+)?)\s*(.+?)\s*$", re.I,
)
_README_NAMES_TO_IDS = {
    "mit license": "MIT", "apache license 2.0": "Apache-2.0",
    "apache 2.0 license": "Apache-2.0", "bsd 3-clause license": "BSD-3-Clause",
    "bsd 2-clause license": "BSD-2-Clause", "mozilla public license 2.0": "MPL-2.0",
}

# Full documents reviewed for this adapter, independent of the classifier's
# permissive recognition patterns. The data files and their provenance are
# pinned in docs/license_strict_verifier_checkpoint.md.
_TEXT_REFERENCES = {
    "MIT": (
        "mit.txt", "mit-benign-owner.txt", "spdx-MIT.txt", "rs5-mit.txt",
        "fedar-mit.txt", "scarv-mit.txt",
        "mit-anfield.txt", "mit-pequeno-risco-5.txt", "mit-risc-v-angelo.txt",
        "mit-riscv-rv32im-axi4-lite-soc.txt", "mit-riscv-verilog.txt",
        "mit-rudi-rv32i.txt", "mit-sparrowrv.txt", "mit-tiny-riscv-cpu.txt",
        "mit-vexiiriscv.txt", "mit-zhulong-riscv-cpu.txt", "mit-chiselv.txt",
        "mit-harv.txt", "mit-hornet.txt", "mit-learn-rv32i-asap.txt",
        "mit-microrv32.txt", "mit-mystic-riscv64.txt", "mit-nox.txt",
        "mit-riscv-core.txt", "mit-riscv-multi-core-lotr.txt",
        "mit-riscv-fpga.txt", "mit-riscv-pipeline.txt", "mit-drim-s.txt",
        "mit-friscv.txt", "mit-riscv-atom.txt", "mit-riscv32-cpu-chisel.txt",
        "mit-risc-v-pipelined-processor.txt",
    ),
    "Apache-2.0": (
        "apache-2.0.txt", "spdx-Apache-2.0.txt", "veer-apache-2.0.txt",
        "flute-apache-2.0.txt", "apache-sifive-freedom-e310.txt",
        "apache-tinyriscv.txt", "apache-riscv-pipeline-core.txt",
        "apache-taiga.txt",
        "sifive-apache-2.0.txt",
    ),
    "BSD-2-Clause": (
        "bsd-2-clause.txt", "spdx-BSD-2-Clause.txt", "spdx-v3.0-BSD-2-Clause.txt",
        "bsd2-f32c.txt", "bsd2-kleine-riscv.txt", "bsd2-mmrisc-1.txt",
        "bsd2-riscv-invicta.txt",
    ),
    "BSD-3-Clause": (
        "spdx-BSD-3-Clause.txt", "aquila-bsd-3-clause.txt",
        "boom-bsd-3-clause.txt",
        "femtorv-bsd-3-clause.txt", "bsd3-minimax.txt", "bsd3-nf5.txt",
        "bsd3-riscuinho.txt", "bsd3-ataradov-riscv.txt",
        "bsd3-homemade-riscv.txt", "bsd3-potato.txt", "bsd3-riscado-v.txt",
        "bsd3-riscv-self.txt", "bsd3-riscv-simple.txt", "bsd3-saturn.txt",
        "bsd3-riscv-mini.txt", "bsd3-darkriscv.txt",
    ),
    "ISC": ("spdx-ISC.txt", "spdx-v3.0-ISC.txt", "picorv32-isc.txt",
            "isc-kianv.txt", "isc-kianv-component.txt", "isc-nerv.txt", "isc-yarvi.txt",
            "isc-rudolv.txt"),
    "Unlicense": ("spdx-Unlicense.txt", "mr1-unlicense.txt"),
    "EPL-2.0": ("spdx-EPL-2.0.txt", "riscv-hls-epl-2.0.txt"),
    "Zlib": ("spdx-Zlib.txt", "spdx-v3.0-Zlib.txt"),
    "CC0-1.0": ("spdx-CC0-1.0.txt",),
    "CC-BY-4.0": ("spdx-CC-BY-4.0.txt",),
    "CC-BY-SA-4.0": ("spdx-CC-BY-SA-4.0.txt",),
    "SHL-0.5": ("spdx-SHL-0.5.txt",),
    "SHL-0.51": ("shl-0.51-cv32e40x.txt", "shl-0.51-croc.md", "spdx-SHL-0.51.txt",
                 "pulpino-shl-0.51.txt"),
    "CERN-OHL-1.1": ("spdx-CERN-OHL-1.1.txt",),
    "CERN-OHL-1.2": ("spdx-CERN-OHL-1.2.txt",),
    "CERN-OHL-P-2.0": ("spdx-CERN-OHL-P-2.0.txt",),
    "CERN-OHL-W-2.0": ("spdx-CERN-OHL-W-2.0.txt", "choosealicense-cern-ohl-w-2.0.txt"),
    "CERN-OHL-S-2.0": ("spdx-CERN-OHL-S-2.0.txt",),
    "TAPR-OHL-1.0": ("spdx-TAPR-OHL-1.0.txt",),
    "MulanPSL-2.0": ("spdx-MulanPSL-2.0.txt", "nutshell-mulanpsl-2.0.txt"),
}

# Deliberately defined local references, not entries on the SPDX License List.
# Each name maps to one complete, immutable project text. The packaged copy is
# the identifier definition; exact bytes and the applicability rule below are
# required before it may become a processor main. No arbitrary LicenseRef tag
# is admitted by the strict SPDX declaration parser.
_LOCAL_REFERENCES = {
    "LicenseRef-VectorBlox-ORCA": (
        "orca-license.txt.gz", "5a0b85689fe2cf576bebafc18bcba4f8b1a19d61aff1bd84785f7db8a7a12401"),
    "LicenseRef-RoaLogic-NonCommercial": (
        "rv12-license.md.gz", "46affa5896f09407e9c175d375da96ce4b7ca2c504a63a316087a3077eebd478"),
    "LicenseRef-Simodense-1.0": (
        "simodense-license.md.gz", "036205c5a52dfc32952f6db40c74972981879c1628f39379a471ba42086b48ea"),
    "LicenseRef-Sodor-Regents-Terms": (
        "sodor-regents-license.txt.gz", "60d5d1530a4b0336dd5e968ce06a84b587e3d0b99789892c1f13ab68485acd5f"),
    "LicenseRef-BlackParrot-UW-Terms": (
        "black-parrot-uw-license.txt.gz", "b0ace3b667b34d741066fbf836b7ddaaccf0240fe469a986e580163ea014e69b"),
    "LicenseRef-FemtoRV-Component-Text": (
        "femtorv-component-license.md.gz", "4caeba424dffe90d86ffa92e9c232a82143181f304f2b48281ea2ff544fea9f7"),
    "LicenseRef-Ultraembedded-Unfilled-Text": (
        "ultraembedded-unfilled-license.txt.gz", "cfe3e4243d5479542e6ab09128f119585c60aea378f030681ce50f8546c01aa4"),
    "LicenseRef-Risco-Project-CERN-Text": (
        "risco-cern-project-license.txt.gz", "548ac8343222ee991a06eeabfee0a1010a9bb229343c061819a319f98743090f"),
    "LicenseRef-Minerva-Project-Text": (
        "minerva-license.txt.gz", "1228141371f2695eaa231af17002f5ca9a310b6b46a2bbf18684523d352d2e28"),
    "LicenseRef-Ridecore-Combined-Text": (
        "ridecore-license.txt.gz", "dc46ff253f0314ab6159675814356a350c6dba4fd96da2793bd0df661e9f4fa3"),
    "LicenseRef-MRiscv-Component-Combined-Text": (
        "mriscvcore-license.txt.gz", "2067f0e0da8ff4f124a9b7709587ccadaae5236ffccb2fb099178cd5c9f38a16"),
    # Exact peer documents for inventory only. No processor-main eligibility
    # is defined while their same-tier relationships remain unresolved.
    "LicenseRef-Rocket-Berkeley-Text": (
        "rocket-berkeley-terms.txt.gz", "54349a017a8a0876fcc5ef281fc37aedbf5a008158395eaad0f589ade7f019cc"),
    "LicenseRef-Rocket-Jtag-Text": (
        "rocket-jtag-terms.txt.gz", "8d0cdcf66ae00aefe3b2f4d48798bca923651cb1ad297ff007b16cfab122ec00"),
    "LicenseRef-Rift-Anti996-Draft-Text": (
        "rift-anti996-draft.txt.gz", "678f1db8ad3b1eaa3bfd78bbaff27c4245aaa7f52e49828821e98f61a56f262e"),
}
_RISCO_CC_SHA = "0eb022222f7a20fabfcb24943180ba034f9ae66ac59fb0699d97f6703e049a8e"
_RISCO_ROLE_PROFILES = (
    # Exact README, optional Portuguese README, MIT document, top and source count.
    ("4666053430ea3a208f0010c96c406236490fb71643fbcd13ad35be2df2705394", None,
     "904759378bad179456f24cfddca0b537a58a06ec09114cbf3bdac72818371092",
     "src/core/core.v", 6),
    ("20d2bd86f7fffc4fa9168655e78106da0826460d1dd18581dd3a0393df26ab7e",
     "6488f75a831c57dd56b06f47079d9c8e9d07962b6e8ea54b6a236609817fedc2",
     "904759378bad179456f24cfddca0b537a58a06ec09114cbf3bdac72818371092",
     "src/core/core.v", 10),
    ("c81505e790bf77675c7e9832bf578e831a3481447b98d67de3dfadc95039a7ed",
     "56b272c68a58d1910b3e3c6c4781a501c97a3c192b464d87f81806be91eebea7",
     "c58649e6342303b635cefe18d8d2d396da5f11d72da1437020784d42d30ce098",
     "rtl/core/core.sv", 17),
    ("c81505e790bf77675c7e9832bf578e831a3481447b98d67de3dfadc95039a7ed",
     "56b272c68a58d1910b3e3c6c4781a501c97a3c192b464d87f81806be91eebea7",
     "c58649e6342303b635cefe18d8d2d396da5f11d72da1437020784d42d30ce098",
     "rtl/core/Grande_Risco5.sv", 21),
)
_LOCAL_READMES = {
    "LicenseRef-RoaLogic-NonCommercial": (
        "rv12-readme.md.gz", "fac8233b9c8b7ff5c548e0e073a854e5f1f93c66ac2e2f34e2d45f7aec550ac0"),
    "LicenseRef-Simodense-1.0": (
        "simodense-readme.md.gz", "f03a15aa08629a5774bbe5b10a795cd9903582c3aa3ccaf616afbfb011cde00e"),
    "LicenseRef-Minerva-Project-Text": (
        "minerva-readme.md.gz", "3f5cdf12d83ef57bcd0dbaada559bce102c21e2b62279862b75c913bdd022235"),
}


def _whole_text_words(text: str) -> str:
    """Ignore only line endings and whitespace runs; retain every word and mark."""
    return " ".join(text.split())


def _verified_document_ids(text: str, candidates: list[str]) -> list[str]:
    """Require the entire document to equal approved full texts in match order."""
    if (not candidates or len(candidates) > 2 or len(set(candidates)) != len(candidates)
            or any(id not in _TEXT_REFERENCES for id in candidates)):
        return []
    root = _SOURCE_ROOT / "license_text_reference"
    try:
        choices = [tuple(_whole_text_words((root / name).read_text(encoding="utf-8"))
                         for name in _TEXT_REFERENCES[id]) for id in candidates]
    except (OSError, UnicodeError):
        return []
    document = _whole_text_words(text)
    valid = {tuple(candidates) for parts in product(*choices)
             if document == " ".join(parts)}
    return sorted(set(candidates)) if len(valid) == 1 else []


def _readme_expression(value: str) -> str | None:
    value = value.strip().rstrip(". ")
    value = _README_NAMES_TO_IDS.get(value.lower(), value)
    try:
        return str(get_spdx_licensing().parse(value, validate=True, strict=True))
    except (ExpressionError, RecursionError):
        return None


def _ancestor_chain(directory: Path) -> list[Path]:
    """Ordered ancestor directories of a non-root directory, root first."""
    return [p for p in reversed([directory, *directory.parents]) if p != Path(".")]


def _relative_source_paths(paths: Any) -> list[str]:
    """Normalized relative source paths; absolute or parent-escaping paths are skipped."""
    relative = []
    for path in paths or []:
        candidate = Path(path).as_posix()
        if not Path(candidate).is_absolute() and ".." not in Path(candidate).parts:
            relative.append(candidate)
    return relative


def _component_directory(paths: list[str]) -> Path:
    """Deepest directory containing every path; the root when they diverge."""
    common: tuple[str, ...] | None = None
    for path in paths:
        parts = Path(path).parent.parts
        if common is None:
            common = parts
            continue
        shared = []
        for part, other in zip(common, parts):
            if part != other:
                break
            shared.append(part)
        common = tuple(shared)
    return Path(*common)


def _scope_resolution(
    top_path: str | None, sources: dict[str, Any],
) -> tuple[str, Path | None, list[Path]]:
    """Resolve the configuration-aware evidence scope (LICENSE 2B).

    A uniquely declared top anchors the processor scope on its ancestor
    chain. Without a top, the deepest directory shared by the configured
    original sources — falling back to the simulation closure — anchors it.
    Configured dependencies that diverge from the processor widen the shared
    directory back to the repository root instead of voting for a component,
    and no source or file count selects a scope. Returns the scope basis,
    the anchor directory (or None), and the ordered anchor chain, root first.
    """
    if top_path and not Path(top_path).is_absolute() and ".." not in Path(top_path).parts:
        directory = Path(top_path).parent
        if str(directory) != ".":
            return "top_declaration", directory, _ancestor_chain(directory)
    paths = (_relative_source_paths(sources.get("source_files"))
             or _relative_source_paths(sources.get("rtl_files")))
    component = _component_directory(paths) if paths else Path(".")
    if str(component) != ".":
        return "configured_sources", component, _ancestor_chain(component)
    return "repository", None, []


def _readme_evidence(root: Path, scope_chain: list[Path]) -> tuple[dict[str, Any], dict[str, set[str]]]:
    """Read a fixed set of README names on the scoped ancestor chain."""
    parents = [Path("."), *scope_chain]
    paths = [(parent / name) for parent in reversed(parents)
             for name in _README_NAMES]
    entries: list[dict[str, str]] = []
    expressions: dict[str, set[str]] = {}
    unreadable: list[str] = []
    scanned = 0
    for relative in paths[:_MAX_README_PATHS]:
        path = root / relative
        if not path.exists() and not path.is_symlink():
            continue
        name = relative.as_posix()
        if (path.is_symlink() or any((root / parent).is_symlink() for parent in relative.parents
                                     if parent != Path("."))
                or not path.is_file() or not path.resolve().is_relative_to(root)):
            unreadable.append(name)
            continue
        try:
            with path.open("rb") as stream:
                data = stream.read(_MAX_README_BYTES + 1)
            truncated = len(data) > _MAX_README_BYTES
            lines = data[:_MAX_README_BYTES].decode("utf-8").splitlines()
        except (OSError, UnicodeError):
            unreadable.append(name)
            continue
        scanned += 1
        if truncated or len(lines) > _MAX_README_LINES:
            unreadable.append(name)
        scope = "repository" if relative.parent == Path(".") else "processor_ancestor"
        in_section = False
        section = ""
        sections: set[str] = set()
        fence: str | None = None
        for index, line in enumerate(lines[:_MAX_README_LINES]):
            fence_match = re.match(r"^\s{0,3}(`{3,}|~{3,})", line)
            if fence_match:
                marker = fence_match.group(1)[0]
                fence = None if fence == marker else (marker if fence is None else fence)
                continue
            if fence is not None:
                continue
            heading = _README_HEADING.match(line)
            if heading:
                in_section, section = True, heading.group(1).lower()
                sections.add(section)
                continue
            if re.match(r"^\s{0,3}#{1,6}\s+", line):
                in_section = False
                continue
            if (_README_RST_HEADING.match(line) and index + 1 < len(lines)
                    and re.match(r"^\s*[=~-]{3,}\s*$", lines[index + 1])):
                in_section, section = True, line.strip().lower()
                sections.add(section)
                continue
            if in_section and re.match(r"^\s*[A-Za-z][^\n]{0,80}$", line) and index + 1 < len(lines) and re.match(r"^\s*[=~-]{3,}\s*$", lines[index + 1]):
                in_section = False
                continue
            notice = _README_NOTICE.match(line)
            if notice:
                candidate = notice.group(1)
                method = "explicit_notice"
            elif in_section and line.strip().lower() in _README_NAMES_TO_IDS:
                candidate = line.strip()
                method = "licensing_section"
            else:
                continue
            expression = _readme_expression(candidate)
            entry = {"path": name, "scope": scope, "method": method,
                     "section": section if in_section else "", "status": "recognized" if expression else "unresolved"}
            if expression:
                entry["expression"] = expression
                expressions.setdefault(name, set()).add(expression)
            entries.append(entry)
        for unresolved_section in sorted(sections - {entry["section"] for entry in entries
                                                    if entry["path"] == name}):
            entries.append({"path": name, "scope": scope, "method": "licensing_section",
                            "section": unresolved_section, "status": "unresolved"})
    return {"scanned_count": scanned, "entries": entries,
            "unreadable_paths": sorted(set(unreadable)),
            "skipped_path_count": max(0, len(paths) - _MAX_README_PATHS)}, expressions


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
        data = path.read_bytes()
        text = data.decode("utf-8")
    except (OSError, UnicodeError):
        return None
    for identifier, (name, digest) in _LOCAL_REFERENCES.items():
        try:
            reference = decompress(((_SOURCE_ROOT / "license_local_reference") / name).read_bytes())
        except (OSError, EOFError, ValueError, ZlibError):
            continue
        if sha256(reference).hexdigest() == digest and data == reference:
            return [identifier]
    matches = identify_license(text)
    if not matches:
        # The installed candidate library does not nominate MulanPSL-2.0.
        # Permit only an independently reviewed, whole-document exact match.
        return _verified_document_ids(text, ["MulanPSL-2.0"])
    return _verified_document_ids(text, [match.id for match in matches])


def _local_main_eligible(
    root: Path, identifier: str, scoped_paths: list[str], top_path: str | None,
    sources: dict[str, Any], hdl_result: dict[str, Any] | None,
) -> bool:
    """Qualify the exact custom text for its pinned processor scope."""
    if identifier == "LicenseRef-VectorBlox-ORCA":
        expected = "LICENSE.txt"
    elif identifier in {"LicenseRef-Sodor-Regents-Terms", "LicenseRef-BlackParrot-UW-Terms",
                        "LicenseRef-Ultraembedded-Unfilled-Text",
                        "LicenseRef-Ridecore-Combined-Text"}:
        expected = "LICENSE"
    elif identifier == "LicenseRef-FemtoRV-Component-Text":
        expected = "FemtoRV/LICENSE.md"
    elif identifier == "LicenseRef-Minerva-Project-Text":
        expected = "LICENSE.txt"
    elif identifier == "LicenseRef-MRiscv-Component-Combined-Text":
        expected = "mriscvcore/LICENSE"
    else:
        expected = "LICENSE.md"
    if scoped_paths != [expected]:
        return False
    if identifier == "LicenseRef-VectorBlox-ORCA":
        return top_path == "ip/orca/hdl/orca.vhd"
    if identifier == "LicenseRef-BlackParrot-UW-Terms":
        return top_path == "bp_top/src/v/bp_unicore.sv"
    if identifier == "LicenseRef-Sodor-Regents-Terms":
        evidence = (hdl_result or {}).get("hdl_evidence", {})
        original = sources.get("source_files") or []
        return (hdl_result is not None and hdl_result.get("main_hdl") == "Scala (Chisel)"
                and hdl_result.get("hdl_status") == "detected"
                and evidence.get("method") == "original_source_framework"
                and evidence.get("source_role") == "authored_original"
                and evidence.get("top") == "Core" and len(original) in {17, 18, 20}
                and all(isinstance(path, str) and path.startswith("src/")
                        and ".." not in Path(path).parts for path in original))
    if identifier == "LicenseRef-FemtoRV-Component-Text":
        permitted = {
            f"FemtoRV/RTL/PROCESSOR/femtorv32_{kind}.v"
            for kind in ("electron", "gracilis", "petitbateau", "quark")
        }
        evidence = (hdl_result or {}).get("hdl_evidence", {})
        return (top_path in permitted
                and hdl_result is not None and hdl_result.get("main_hdl") == "Verilog"
                and hdl_result.get("hdl_status") == "detected"
                and evidence.get("method") == "top_declaration"
                and evidence.get("source_role") == "simulation_direct_rtl"
                and not sources.get("source_files")
                and sources.get("rtl_files") == [top_path])
    if identifier == "LicenseRef-Ultraembedded-Unfilled-Text":
        evidence = (hdl_result or {}).get("hdl_evidence", {})
        configured = sources.get("rtl_files") or []
        return (top_path == "core/riscv/riscv_core.v"
                and hdl_result is not None and hdl_result.get("main_hdl") == "Verilog"
                and hdl_result.get("hdl_status") == "detected"
                and evidence.get("method") == "top_declaration"
                and evidence.get("source_role") == "simulation_direct_rtl"
                and not sources.get("source_files") and len(configured) == 16
                and all(isinstance(path, str) for path in configured)
                and len(set(configured)) == len(configured)
                and all(path.startswith("core/riscv/")
                        and path.endswith(".v") and ".." not in Path(path).parts
                        for path in configured)
                and top_path in configured)
    if identifier == "LicenseRef-Ridecore-Combined-Text":
        evidence = (hdl_result or {}).get("hdl_evidence", {})
        configured = sources.get("rtl_files") or []
        return (top_path == "src/fpga/pipeline.v"
                and hdl_result is not None and hdl_result.get("main_hdl") == "Verilog"
                and hdl_result.get("hdl_status") == "detected"
                and evidence.get("method") == "top_declaration"
                and evidence.get("source_role") == "simulation_direct_rtl"
                and not sources.get("source_files") and isinstance(configured, list)
                and len(configured) == 39
                and all(isinstance(path, str) and path.startswith("src/fpga/")
                        and path.endswith(".v") and ".." not in Path(path).parts
                        for path in configured)
                and len(set(configured)) == 39 and top_path in configured)
    if identifier == "LicenseRef-MRiscv-Component-Combined-Text":
        evidence = (hdl_result or {}).get("hdl_evidence", {})
        configured = sources.get("rtl_files") or []
        return (top_path == "mriscvcore/mriscvcore.v"
                and hdl_result is not None and hdl_result.get("main_hdl") == "Verilog"
                and hdl_result.get("hdl_status") == "detected"
                and evidence.get("method") == "top_declaration"
                and evidence.get("source_role") == "simulation_direct_rtl"
                and not sources.get("source_files") and isinstance(configured, list)
                and len(configured) == 9
                and all(isinstance(path, str) and path.startswith("mriscvcore/")
                        and path.endswith(".v") and ".." not in Path(path).parts
                        for path in configured)
                and len(set(configured)) == 9 and top_path in configured)
    name, digest = _LOCAL_READMES[identifier]
    readme = root / "README.md"
    try:
        packaged = decompress(((_SOURCE_ROOT / "license_local_reference") / name).read_bytes())
        if (readme.is_symlink() or readme.stat().st_size > _MAX_README_BYTES
                or sha256(packaged).hexdigest() != digest or readme.read_bytes() != packaged):
            return False
    except (OSError, EOFError, ValueError, ZlibError):
        return False
    if identifier == "LicenseRef-RoaLogic-NonCommercial":
        return top_path == "rtl/verilog/core/riscv_core.sv"
    if identifier == "LicenseRef-Minerva-Project-Text":
        originals = sources.get("source_files") or []
        simulation = sources.get("rtl_files") or []
        evidence = (hdl_result or {}).get("hdl_evidence", {})
        return (top_path is None and hdl_result is not None
                and hdl_result.get("main_hdl") == "Python (Amaranth)"
                and hdl_result.get("hdl_status") == "detected"
                and hdl_result.get("generated_rtl") is True
                and evidence.get("method") == "original_source_framework"
                and evidence.get("source_role") == "authored_original"
                and evidence.get("top") == "minerva_cpu"
                and simulation == ["minerva_cpu.v"]
                and len(originals) == 23 and len(set(originals)) == 23
                and all(isinstance(path, str) and path.startswith("minerva/")
                        and path.endswith(".py") and ".." not in Path(path).parts
                        for path in originals))
    configured = (_relative_source_paths(sources.get("source_files"))
                  + _relative_source_paths(sources.get("rtl_files")))
    return bool(configured) and all(path.startswith("FPGA_Implementation_AXI_peripheral/")
                                    for path in configured)


def _pinned_file_digest(root: Path, name: str, limit: int) -> str | None:
    path = root / name
    try:
        if (path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(root)
                or path.stat().st_size > limit):
            return None
        return sha256(path.read_bytes()).hexdigest()
    except (OSError, ValueError):
        return None


def _pinned_scr1_exception_notice(
    root: Path, scoped_paths: list[str], top_path: str | None,
    sources: dict[str, Any], hdl_result: dict[str, Any] | None,
) -> bool:
    """Apply the exact SCR1 project notice to its complete SHL-2.0 exception."""
    top = "src/core/scr1_core_top.sv"
    configured = sources.get("rtl_files") or []
    evidence = (hdl_result or {}).get("hdl_evidence", {})
    if (scoped_paths != ["LICENSE"] or top_path != top
            or sources.get("source_files") or not isinstance(configured, list)
            or len(configured) != 21
            or not all(isinstance(path, str) and path.startswith("src/core/")
                       and path.endswith(".sv") and ".." not in Path(path).parts
                       for path in configured)
            or len(set(configured)) != 21 or top not in configured
            or sha256("\n".join(configured).encode("utf-8")).hexdigest()
               != "068bd06f69152546b8bb391894fd5b62437d1ae5d9c900366ce8f9138941b860"
            or hdl_result is None or hdl_result.get("main_hdl") != "SystemVerilog"
            or hdl_result.get("hdl_status") != "detected"
            or evidence.get("method") != "top_declaration"
            or evidence.get("source_role") != "simulation_direct_rtl"
            or _pinned_file_digest(root, top, 64 * 1024)
               != "27f06641ee2a04fdbc38ad93ba0e19f2153398c8ec00101b5500bfcd368a11a4"
            or _pinned_file_digest(root, "README.md", _MAX_README_BYTES)
               != "18eeb2fa460c0e6d4aea6c4015d51c62e315a9a87d1738f0b6c5a281c5259596"
            or _pinned_file_digest(root, "LICENSE", _MAX_BYTES)
               != "6823a19d8397f32c94d1197c0b1e917d93d5f2efdfcb10ef0deb6afd9bc15da7"):
        return False
    try:
        official = decompress(((_SOURCE_ROOT / "license_exception_reference")
                               / "spdx-shl-2.0.txt.gz").read_bytes())
        if sha256(official).hexdigest() != "0d4bb5faca4b9bb1b22a56369bc7f3380a8ee5a2d228f0ebcd2fe95d8b10a62f":
            return False
        source = (root / "LICENSE").read_bytes().decode("utf-8-sig")
        return " ".join(source.split()) == " ".join(official.decode("utf-8").split())
    except (OSError, UnicodeError, EOFError, ValueError, ZlibError):
        return False


def _pinned_risco_hardware_role(
    root: Path, scoped_paths: list[str], top_path: str | None,
    sources: dict[str, Any], hdl_result: dict[str, Any] | None,
    top_header: SourceHeader | None,
) -> dict[str, Any] | None:
    """Elect only the hardware role of six exact three-document projects.

    The reviewed READMEs assign the project/processor to the CERN document,
    software to MIT, and documentation to CC BY-SA. The local ID preserves
    the actual CERN text, which differs from the published standard text.
    """
    if (scoped_paths != ["LICENSE", "LICENSE-CC", "LICENSE-MIT"]
            or not top_path or not hdl_result
            or hdl_result.get("hdl_status") != "detected"
            or (top_header and (top_header.read_error or top_header.invalid
                                   or top_header.expressions))):
        return None
    evidence = hdl_result.get("hdl_evidence", {})
    if evidence.get("method") != "top_declaration":
        return None
    configured = sources.get("rtl_files") or []
    if (sources.get("source_files") or not isinstance(configured, list)
            or not all(isinstance(path, str) for path in configured)
            or len(set(configured)) != len(configured)
            or top_path not in configured):
        return None
    matches = [profile for profile in _RISCO_ROLE_PROFILES
               if profile[3] == top_path and profile[4] == len(configured)]
    if len(matches) != 1:
        return None
    readme_sha, portuguese_sha, mit_sha, _, _ = matches[0]
    if hdl_result.get("main_hdl") != ("Verilog" if top_path.endswith(".v")
                                       else "SystemVerilog"):
        return None
    prefix = "src/core/" if top_path.endswith(".v") else "rtl/core/"
    if any(not path.startswith(prefix) or ".." in Path(path).parts
           or Path(path).suffix.lower() not in {".v", ".sv"}
           for path in configured):
        return None
    expected = {
        "LICENSE": _LOCAL_REFERENCES["LicenseRef-Risco-Project-CERN-Text"][1],
        "LICENSE-MIT": mit_sha,
        "LICENSE-CC": _RISCO_CC_SHA,
        "README.md": readme_sha,
    }
    if any(_pinned_file_digest(root, path, _MAX_README_BYTES if path.startswith("README")
                               else _MAX_BYTES) != digest
           for path, digest in expected.items()):
        return None
    portuguese = root / "README_pt.md"
    if portuguese_sha is None:
        if portuguese.exists() or portuguese.is_symlink():
            return None
    elif _pinned_file_digest(root, "README_pt.md", _MAX_README_BYTES) != portuguese_sha:
        return None
    return {
        "hardware": {"path": "LICENSE", "identifier": "LicenseRef-Risco-Project-CERN-Text",
                     "text_sha256": expected["LICENSE"]},
        "software": {"path": "LICENSE-MIT", "declared_identifier": "MIT",
                     "text_sha256": mit_sha},
        "documentation": {"path": "LICENSE-CC", "declared_identifier": "CC-BY-SA-4.0",
                          "text_sha256": _RISCO_CC_SHA},
        "notice_paths": ["README.md"] + (["README_pt.md"] if portuguese_sha else []),
    }


def _pinned_cva5_project_conflict(root: Path, scoped_paths: list[str],
                                  top_path: str | None) -> bool:
    """Keep the reviewed CVA5 project Solderpad notice distinct from Apache text."""
    return (top_path == "core/cva5.sv" and scoped_paths == ["LICENSE"]
            and _pinned_file_digest(root, "LICENSE", _MAX_BYTES)
            == "7469dea44c718c4e87b30bbc4cbfceeba0cd287f49af0d0d52dbd9040829b1c8"
            and _pinned_file_digest(root, "README.md", _MAX_README_BYTES)
            == "60a98df371efc39645c6d430a07b8fd8e15abda12282f59c493add70f6bddc13")


def _pinned_cva6_original_top_notice(
    root: Path, sources: dict[str, Any], hdl_result: dict[str, Any] | None,
    scoped_paths: list[str],
) -> dict[str, str] | None:
    """Attribute the pinned original CVA6 processor, not its absent generated adapter.

    The config's generated top instantiates ``cva6``. This exact source and
    source-set profile has a complete processor notice; peer root documents
    remain separate evidence and cannot be used as substitute proof.
    """
    if (not hdl_result or hdl_result.get("hdl_status") != "unresolved"
            or hdl_result.get("generated_rtl") is not True
            or hdl_result.get("hdl_evidence", {}).get("top") != "cva6_processorci"
            or hdl_result.get("hdl_evidence", {}).get("reason")
            != "original_framework_unrecognized"
            or sources.get("source_revision")
            != "c62515de1a624d0c10a8bf4592028464dfe76b83"
            or scoped_paths != ["LICENSE", "LICENSE.Berkeley", "LICENSE.SiFive"]):
        return None
    originals, simulation = sources.get("source_files"), sources.get("rtl_files")
    if (not isinstance(originals, list) or not isinstance(simulation, list)
            or any(not isinstance(path, str) for path in [*originals, *simulation])
            or "core/cva6.sv" not in originals
            or sha256("\0".join(originals).encode()).hexdigest()
            != "85a1884b0252a261ed9167eae287332bef7152f0ec8de1a0b2ee99eea0b2132f"
            or sha256("\0".join(simulation).encode()).hexdigest()
            != "d15bce49db66690bbd43756adc868304dee87261fd195f9e3521af613ccc88ff"):
        return None
    pins = {
        "core/cva6.sv": "29dc885c1291aab2ac11c2437957010266ed49b27a5f4f45fc1f8440c36be2b9",
        "LICENSE": "b41106a9d0de1cf6ab4ea56bedf677503085c0570248f37fe2cdf657a5e72601",
        "LICENSE.Berkeley": "54c5a8c0be80052cb17867634ec02ec06700b7bb4517ae189cc780aba2cc7c9c",
        "LICENSE.SiFive": "63b453c2c3f5e5d31007f55eaacc2b72e8b7a40e6ab33eae6972ba010fa7acc4",
    }
    if any(_pinned_file_digest(root, path, _MAX_BYTES) != digest
           for path, digest in pins.items()):
        return None
    if read_pinned_top_notice(root, "core/cva6.sv") != "SHL-0.51":
        return None
    return {"identifier": "SHL-0.51", "entrypoint": "core/cva6.sv",
            "source_sha256": pins["core/cva6.sv"]}


def _pinned_e603_restricted_readme(
    root: Path, sources: dict[str, Any], hdl_result: dict[str, Any] | None,
    top_path: str | None,
) -> dict[str, str] | None:
    """Expose exact academic-use terms as unresolved, never as a LicenseRef."""
    if (not hdl_result or hdl_result.get("hdl_status") != "detected"
            or hdl_result.get("hdl_evidence", {}).get("method") != "top_declaration"
            or hdl_result.get("hdl_evidence", {}).get("top") != "e603_core_rams"
            or top_path != "design/core/e603_core_rams.v"
            or sources.get("source_revision")
            != "b246aaa5343b195c0e73ab0776871a3a60b29e0d"):
        return None
    simulation = sources.get("rtl_files")
    if (not isinstance(simulation, list)
            or any(not isinstance(path, str) for path in simulation)
            or sha256("\0".join(simulation).encode()).hexdigest()
            != "ec2f6d2f0959f27f8297c1cc108375e783f4ba28852068cf5e0582ac8a625c1d"):
        return None
    readme = "40795070b322062dd83184d23fd67457de8d2d19b849d259144ab9417897f5b7"
    top = "f9d784f21dedd00afad3b77ac087d4b618cae9b280c6e5b50dfc13cd907361f8"
    if (_pinned_file_digest(root, "README.md", _MAX_README_BYTES) != readme
            or _pinned_file_digest(root, top_path, _MAX_BYTES) != top):
        return None
    return {"path": "README.md", "sha256": readme,
            "notice": "academic_or_educational_use_only; commercial_license_required",
            "complete_processor_terms": "unavailable"}


def _pinned_original_source_declaration(
    root: Path, sources: dict[str, Any], hdl_result: dict[str, Any] | None,
) -> dict[str, Any] | None:
    """Qualify the Nax generator entrypoint against its authored source set.

    This is an inference about configured generator sources; it does not claim
    a declaration on the unavailable generated Verilog output.
    """
    if not hdl_result or hdl_result.get("hdl_status") != "detected" or not hdl_result.get("generated_rtl"):
        return None
    evidence = hdl_result.get("hdl_evidence", {})
    entrypoint = "src/main/scala/naxriscv/Gen.scala"
    if (hdl_result.get("main_hdl") != "SpinalHDL"
            or evidence.get("method") != "original_source_framework"
            or evidence.get("source_role") != "authored_original"
            or evidence.get("top") != "NaxRiscv"
            or entrypoint not in evidence.get("paths", [])):
        return None
    paths = sources.get("source_files") or []
    if (len(paths) != 124 or any(not isinstance(path, str) for path in paths)
            or len(set(paths)) != len(paths)
            or any(not path.startswith("src/main/scala/naxriscv/")
                   or ".." in Path(path).parts or not path.endswith(".scala") for path in paths)
            or entrypoint not in paths):
        return None
    tagged = 0
    for path in paths:
        header = read_source_header(root, path)
        if (header is None or header.read_error or header.invalid
                or header.expressions not in ((), ("MIT",))):
            return None
        if path == entrypoint and header.expressions != ("MIT",):
            return None
        tagged += bool(header.expressions)
    if tagged != 110:
        return None
    return {"identifier": "MIT", "entrypoint": entrypoint,
            "configured_original_count": 124, "matching_declarations": 110,
            "untagged_original_count": 14, "generated_output_declaration": "unavailable"}


def _explicit_gnu_project_notice(
    root: Path, scoped_paths: list[str],
) -> tuple[str, list[str]] | None:
    """Accept two complete, source-pinned project elections as notice evidence.

    GNU license bodies do not elect ``-only`` versus ``-or-later``. These
    references are explicit project notices, kept separate from the strict
    full-license text corpus. A nearer or peer document blocks this route.
    """
    references = _SOURCE_ROOT / "license_notice_reference"
    if scoped_paths == ["LICENSE.md"]:
        candidate = root / "LICENSE.md"
        try:
            if (not candidate.is_symlink() and candidate.stat().st_size <= 4096
                    and candidate.read_bytes() == (references / "fede-gpl3-later.txt").read_bytes()):
                return "GPL-3.0-or-later", ["LICENSE.md"]
        except OSError:
            return None
    if scoped_paths == ["LICENSE"]:
        document = root / "LICENSE"
        readme = root / "README.md"
        try:
            if (not document.is_symlink() and not readme.is_symlink()
                    and document.stat().st_size <= 40 * 1024
                    and readme.stat().st_size <= 4096
                    and document.read_bytes() == (references / "dv-gpl-v3-body.txt").read_bytes()
                    and readme.read_bytes()
                    == (references / "dv-cpu-rv-gpl3-later-readme.md").read_bytes()):
                return "GPL-3.0-or-later", ["README.md", "LICENSE"]
        except OSError:
            return None
    return None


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


def _repository_source_headers(root: Path, configured: set[str]) -> tuple[dict[str, Any], set[str]]:
    """Inventory header-only licenses of supported sources the configuration does not claim.

    The walk is bounded and deterministic: it prunes the same directories as
    document discovery, never follows symlinks, and counts every encountered
    link as incomplete coverage. The traversal itself is bounded too: at most
    _MAX_REPO_VISIT_ENTRIES directory entries (visited directories plus their
    files) are walked in sorted order, so exceeding the budget stops the walk
    at a fixed point and reports incomplete coverage. Candidates are supported
    source kinds absent from the configured source lists; at most
    _MAX_REPO_SOURCE_PATHS are read, each under the same per-file 16 KiB and
    100-line limits as read_source_header, bounding total bytes to the path cap
    times that limit. Discovered expressions are repository inventory only:
    they never select or compete for a main license.
    """
    candidates: list[str] = []
    overflow = 0
    symlinks = 0
    visited = 0
    traversal_limited = False
    for directory, folders, files in os.walk(root, followlinks=False):
        base = Path(directory)
        symlinks += sum(1 for name in folders if (base / name).is_symlink())
        folders[:] = sorted(name for name in folders
                            if name not in _PRUNED and not (base / name).is_symlink())
        if visited + 1 + len(files) > _MAX_REPO_VISIT_ENTRIES:
            # Sorted directory and file order fixes the truncation point.
            traversal_limited = True
            break
        visited += 1 + len(files)
        for name in sorted(files):
            path = base / name
            if path.suffix.lower() not in _SUFFIXES:
                continue
            relative = path.relative_to(root).as_posix()
            if relative in configured:
                continue
            if path.is_symlink():
                symlinks += 1
                continue
            if len(candidates) < _MAX_REPO_SOURCE_PATHS:
                candidates.append(relative)
            else:
                overflow += 1
    scanned = 0
    unreadable = 0
    invalid = 0
    examples: dict[str, list[str]] = {}
    for relative in candidates:
        header = read_source_header(root, relative)
        if header is None:
            continue
        scanned += 1
        if header.read_error:
            unreadable += 1
        if header.invalid:
            invalid += 1
        for expression in header.expressions:
            examples.setdefault(expression, []).append(relative)
    evidence = {
        "scanned_count": scanned,
        "expression_count": len(examples),
        "expressions": [
            {"expression": expression, "paths": sorted(examples[expression])[:_MAX_EVIDENCE_PATHS],
             "path_count": len(examples[expression]), "source_roles": [_REPO_ROLE]}
            for expression in sorted(examples)[:_MAX_EVIDENCE_EXPRESSIONS]
        ],
        "invalid_path_count": invalid,
        "read_error_count": unreadable,
        "symlink_path_count": symlinks,
        "skipped_path_count": overflow,
        "traversal_limit_reached": traversal_limited,
        "traversal_visited_entries": visited,
        "scan_complete": not (symlinks or overflow or unreadable or traversal_limited),
    }
    return evidence, set(examples)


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
    license documents. The evidence scope resolves from the configured top
    source path, else from the component directory shared by the configured
    sources; dependencies never vote for a scope by count. Other files are an
    inventory, never a legal attribution.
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
    # The configuration claims these paths; the repository scan covers the rest.
    configured = {Path(path).as_posix() for field in ("source_files", "rtl_files")
                  for path in sources.get(field) or []}
    configured.update(Path(path).as_posix() for path in overrides)
    if top_path:
        configured.add(top_path)
    repo_evidence, repo_expressions = _repository_source_headers(root, configured)
    top_expression = None
    top_method = "top_source_spdx"
    top_ambiguous = False
    if top_header:
        # A truncated or undecodable header can hide a later conflicting tag.
        # Keep known expressions in the inventory without promoting one to main.
        top_ambiguous = (top_header.invalid or len(top_header.expressions) > 1
                         or bool(top_header.expressions and top_header.read_error))
        if not top_ambiguous and top_header.expressions:
            top_expression = top_header.expressions[0]
        elif not top_ambiguous and not top_header.read_error and top_path:
            if read_apache_notice(root, top_path, overrides.get(top_path)):
                top_expression = "Apache-2.0"
                top_method = "top_source_apache_notice"
            else:
                top_expression = read_pinned_top_notice(root, top_path, overrides.get(top_path))
                if top_expression:
                    top_method = "top_source_complete_notice"
    docs, complete = _documents(root)
    by_path: dict[str, list[str]] = {}
    unreadable: list[str] = []
    unrecognized: list[str] = []
    for path in docs:
        relative = path.relative_to(root).as_posix()
        ids = _document_ids(path)
        if ids is None:
            unreadable.append(relative)
            complete = False
        elif ids:
            by_path[relative] = ids
        else:
            unrecognized.append(relative)
    scope_basis, scope_anchor, scope_chain = _scope_resolution(top_path, sources)
    readme, readme_by_path = _readme_evidence(root, scope_chain)

    # A document's presence establishes the closest applicable directory,
    # even when its text cannot be classified. A weaker root document cannot
    # stand in for an unreadable or unrecognized component document.
    document_paths = sorted(path.relative_to(root).as_posix() for path in docs)
    scoped_paths: list[str] = []
    for parent in [*reversed(scope_chain), Path(".")]:
        matches = [name for name in document_paths if Path(name).parent == parent]
        if matches:
            scoped_paths = sorted(matches)
            break
    scoped = sorted({identifier for path in scoped_paths for identifier in by_path.get(path, [])})
    gnu_notice = _explicit_gnu_project_notice(root, scoped_paths)
    original_declaration = _pinned_original_source_declaration(root, sources, hdl_result)
    risco_roles = _pinned_risco_hardware_role(
        root, scoped_paths, top_path, sources, hdl_result, top_header)
    cva5_conflict = _pinned_cva5_project_conflict(root, scoped_paths, top_path)
    cva6_notice = _pinned_cva6_original_top_notice(root, sources, hdl_result, scoped_paths)
    e603_restriction = _pinned_e603_restricted_readme(root, sources, hdl_result, top_path)
    scr1_exception = _pinned_scr1_exception_notice(root, scoped_paths, top_path, sources, hdl_result)
    main = top_expression
    method = top_method if main else "none"
    status = "detected" if main else "undetected"
    main_candidates: list[str] = []
    if not main and top_ambiguous:
        status, method = "ambiguous", "invalid_or_conflicting_top_spdx"
        main_candidates = sorted(top_header.expressions)
    elif not main and cva5_conflict:
        status, method = "ambiguous", "pinned_project_notice_conflict"
    elif not main and cva6_notice:
        main, status, method = ("SHL-0.51", "inferred", "pinned_original_processor_notice")
    elif not main and e603_restriction:
        status, method = "unrecognized", "pinned_restricted_readme_notice"
    elif not main and scr1_exception:
        main, status, method = ("Apache-2.0 WITH SHL-2.0", "inferred",
                                "pinned_project_exception_notice")
    elif not main and risco_roles:
        main, status, method = (risco_roles["hardware"]["identifier"], "inferred",
                                "pinned_project_role_notice")
        scoped_paths = ["LICENSE"]
    elif not main and gnu_notice and not (top_header and top_header.read_error):
        main, status, method = gnu_notice[0], "inferred", "explicit_gnu_project_notice"
        scoped_paths = gnu_notice[1]
    elif not main and original_declaration and not scoped_paths:
        main, status, method = original_declaration["identifier"], "inferred", "consistent_original_source_spdx"
    elif not main and len(scoped) == 1 and scoped[0] in _LOCAL_REFERENCES:
        if _local_main_eligible(root, scoped[0], scoped_paths, top_path, sources, hdl_result):
            main, status, method = scoped[0], "inferred", "exact_local_license_document"
        else:
            status, method = "unrecognized", "unqualified_local_license_document"
    elif not main and len(scoped) == 1 and not any(
            path in unrecognized for path in scoped_paths):
        main, status = scoped[0], "inferred"
        method = "component_license_document" if scoped_paths[0].count("/") else "root_license_document"
    elif not main and scoped and any(path in unrecognized for path in scoped_paths):
        # A same-tier document with known, unrecognized terms may change the
        # main expression. Keep a readable result when a peer is unreadable,
        # but do not infer it over a known additional license document.
        status, method = "ambiguous", "incomplete_scoped_documents"
        main_candidates = scoped
    elif not main and len(scoped) > 1:
        status, method = "ambiguous", "conflicting_scoped_documents"
        main_candidates = scoped
    elif not main:
        # Only READMEs on the scope chain were scanned. The closest one with
        # licensing evidence (including unresolved evidence) is the fallback.
        # An unresolved component document cannot be bypassed by an ancestor
        # README; a notice at that component or deeper can still resolve it.
        document_depth = max((path.count("/") for path in scoped_paths), default=0)
        relevant_readmes = ({entry["path"] for entry in readme["entries"]}
                            | set(readme["unreadable_paths"]))
        if scoped_paths:
            relevant_readmes = {path for path in relevant_readmes
                                if path.count("/") >= document_depth}
        if relevant_readmes:
            depth = max(path.count("/") for path in relevant_readmes)
            closest_paths = sorted(path for path in relevant_readmes if path.count("/") == depth)
            candidates = sorted({identifier for path in closest_paths
                                 for identifier in readme_by_path.get(path, set())})
            unresolved = any(entry["path"] in closest_paths and entry["status"] == "unresolved"
                             for entry in readme["entries"])
            incomplete = any(path in readme["unreadable_paths"] for path in closest_paths)
            if len(candidates) == 1 and not unresolved and not incomplete:
                main, status, method = candidates[0], "inferred", "readme_license_notice"
                scoped_paths = closest_paths
            elif candidates:
                status, method = "ambiguous", "conflicting_or_incomplete_readme"
                main_candidates = candidates
                scoped_paths = closest_paths
            else:
                status, method = "unrecognized", "unrecognized_readme_notice"
                scoped_paths = closest_paths
        elif scoped_paths:
            status, method = "unrecognized", "unrecognized_scoped_documents"
    role_others = ({"MIT", "CC-BY-SA-4.0"}
                   if method == "pinned_project_role_notice" else set())
    other = sorted(({id for ids in by_path.values() for id in ids} | header_expressions
                    | repo_expressions
                    | {id for ids in readme_by_path.values() for id in ids} | role_others)
                   - ({main} if main else set()))
    evidence_paths = [top_path] if top_expression or top_ambiguous else scoped_paths
    if method == "pinned_project_notice_conflict":
        evidence_paths = ["LICENSE", "README.md"]
    if method == "pinned_project_exception_notice":
        evidence_paths = ["LICENSE", "README.md", top_path]
    if method == "consistent_original_source_spdx":
        evidence_paths = [original_declaration["entrypoint"]]
    if method == "pinned_original_processor_notice":
        evidence_paths = [cva6_notice["entrypoint"]]
    if method == "pinned_restricted_readme_notice":
        evidence_paths = [e603_restriction["path"]]
    processor_scope = (top_expression or top_ambiguous
                       or method in {"consistent_original_source_spdx", "pinned_original_processor_notice",
                                     "pinned_restricted_readme_notice",
                                     "pinned_project_role_notice",
                                     "pinned_project_notice_conflict"}
                       or any(
        Path(path).parent != Path(".") for path in scoped_paths
    ))
    scan_complete = (complete
                     and not (header_evidence["read_error_count"]
                              or header_evidence["skipped_path_count"]
                              or readme["unreadable_paths"]
                              or readme["skipped_path_count"])
                     and repo_evidence["scan_complete"])
    evidence = {"method": method,
                "paths": evidence_paths,
                "scope": "processor" if processor_scope else "repository",
                "scope_basis": scope_basis,
                "scope_directories": [scope_anchor.as_posix()] if scope_anchor else [],
                "scan_complete": scan_complete,
                "unreadable_paths": unreadable,
                "unrecognized_paths": unrecognized,
                "source_headers": header_evidence,
                "repository_headers": repo_evidence,
                "readme_sections": readme}
    if method == "pinned_project_exception_notice":
        evidence["project_exception"] = {
            "base_license": "Apache-2.0", "exception": "SHL-2.0",
            "official_exception_sha256":
                "0d4bb5faca4b9bb1b22a56369bc7f3380a8ee5a2d228f0ebcd2fe95d8b10a62f",
            "source_document_sha256":
                "6823a19d8397f32c94d1197c0b1e917d93d5f2efdfcb10ef0deb6afd9bc15da7",
            "readme_sha256":
                "18eeb2fa460c0e6d4aea6c4015d51c62e315a9a87d1738f0b6c5a281c5259596",
            "top_source_sha256":
                "27f06641ee2a04fdbc38ad93ba0e19f2153398c8ec00101b5500bfcd368a11a4",
        }
    local_ids = sorted(({id for ids in by_path.values() for id in ids}) & _LOCAL_REFERENCES.keys())
    if local_ids:
        evidence["local_references"] = [
            {"identifier": identifier, "text_sha256": _LOCAL_REFERENCES[identifier][1],
             "reference_file": "src/license_local_reference/" + _LOCAL_REFERENCES[identifier][0],
             "paths": sorted(path for path, ids in by_path.items() if identifier in ids)}
            for identifier in local_ids]
    if method == "consistent_original_source_spdx":
        evidence["original_source_declaration"] = original_declaration
    if method == "pinned_original_processor_notice":
        evidence["original_processor_notice"] = cva6_notice
    if method == "pinned_restricted_readme_notice":
        evidence["project_restriction"] = e603_restriction
    if method == "pinned_project_role_notice":
        evidence["role_assignments"] = risco_roles
    if method == "pinned_project_notice_conflict":
        evidence["conflicting_project_notice"] = {
            "root_document": {"path": "LICENSE", "identifier": "Apache-2.0"},
            "readme": {"path": "README.md", "stated_license": "Solderpad License Version 2.1"},
        }
    if status == "ambiguous":
        evidence["main_candidates"] = main_candidates
    if revision is not None:
        evidence["source_revision"] = revision
    return {"main_license": main, "other_licenses": other,
            "license_status": status,
            "license_evidence": evidence}
