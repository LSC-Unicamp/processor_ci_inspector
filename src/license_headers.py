"""Read SPDX declarations from the leading comments of configured sources."""

from __future__ import annotations

import codecs
import os
import re
import stat
from hashlib import sha256
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from license_expression import ExpressionError, get_spdx_licensing


_MAX_BYTES = 16 * 1024
_MAX_LINES = 100
_MARKER = re.compile(r"^SPDX-License-Identifier[ \t]*:", re.I | re.ASCII)
_spdx_licensing = cache(get_spdx_licensing)
_APACHE_NOTICE = " ".join("""Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at
http://www.apache.org/licenses/LICENSE-2.0
Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.""".split())
_PINNED_TOP_NOTICES = {
    " ".join("""Copyright 2017-2019 ETH Zurich and University of Bologna.
Copyright and related rights are licensed under the Solderpad Hardware
License, Version 0.51 (the "License"); you may not use this file except in
compliance with the License. You may obtain a copy of the License at
http://solderpad.org/licenses/SHL-0.51. Unless required by applicable law
or agreed to in writing, software, hardware and materials distributed under
this License is distributed on an "AS IS" BASIS, WITHOUT WARRANTIES OR
CONDITIONS OF ANY KIND, either express or implied. See the License for the
specific language governing permissions and limitations under the License.
Author: Florian Zaruba, ETH Zurich
Date: 19.03.2017
Description: CVA6 Top-level module""".split()): "SHL-0.51",
    " ".join("""Copyright 2017-2019 ETH Zurich and University of Bologna.
Copyright and related rights are licensed under the Solderpad Hardware
License, Version 0.51 (the "License"); you may not use this file except in
compliance with the License. You may obtain a copy of the License at
http://solderpad.org/licenses/SHL-0.51. Unless required by applicable law
or agreed to in writing, software, hardware and materials distributed under
this License is distributed on an "AS IS" BASIS, WITHOUT WARRANTIES OR
CONDITIONS OF ANY KIND, either express or implied. See the License for the
specific language governing permissions and limitations under the License.
Author: Florian Zaruba, ETH Zurich
Date: 19.03.2017
Description: Ariane Top-level module""".split()): "SHL-0.51",
    " ".join("""Super RISC-V - superscalar dual-issue RISC-V processor
Copyright (C) 2024 Dominik Salvet
This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.
This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
GNU General Public License for more details.
You should have received a copy of the GNU General Public License
along with this program. If not, see <https://www.gnu.org/licenses/>.
TODO: use asynchronous low active reset""".split()): "GPL-3.0-or-later",
    " ".join("""RVOOM! Risc-V superscalar O-O
Copyright (C) 2019-22 Paul Campbell - paul@taniwha.com
This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.
This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.
You should have received a copy of the GNU General Public License
along with this program.  If not, see <http://www.gnu.org/licenses/>.""".split()):
        "GPL-3.0-or-later",
}
_PINNED_VHDL_TOP_SOURCES = {
    "lib/gaisler/noelv/subsys/noelvcpu.vhd": (
        "78e78ad93528e1eafe0cb377a2c83d576e19e0f0cd01a6ea0a307fc98e589265",
        "GPL-2.0-or-later"),
    "lib/gaisler/leon3v3/leon3x.vhd": (
        "92a2733214d6d9a7891809ffc443ce748dcd0021d5017f240c0c17fbc277f987",
        "GPL-2.0-or-later"),
}


@dataclass(frozen=True)
class SourceHeader:
    expressions: tuple[str, ...] = ()
    invalid: bool = False
    read_error: str | None = None


@dataclass(frozen=True)
class _CommentSyntax:
    line: str
    block_start: str = ""
    block_end: str = ""
    boundary: re.Pattern[str] | None = None


_C_BOUNDARY = re.compile(r"\*/")
_C_STYLE = _CommentSyntax("//", "/*", "*/", _C_BOUNDARY)
_VHDL = _CommentSyntax("--", "/*", "*/", _C_BOUNDARY)
_LANGUAGES = {
    "verilog": _C_STYLE,
    "systemverilog": _C_STYLE,
    "vhdl": _VHDL,
    "scala": _CommentSyntax("//", "/*", "*/", re.compile(r"/\*|\*/")),
    "python": _CommentSyntax("#"),
    "bluespec": _C_STYLE,
    "bluespec classic": _CommentSyntax("--", "{-", "-}", re.compile(r"\{-|-\}")),
}
_SUFFIXES = {
    ".v": "verilog", ".sv": "systemverilog", ".vh": "verilog", ".svh": "systemverilog",
    ".vhd": "vhdl", ".vhdl": "vhdl", ".scala": "scala", ".py": "python",
    ".bsv": "bluespec", ".bs": "bluespec classic",
}


def _read_prefix(root: Path, relative: Path) -> tuple[bytes, bool] | None:
    """Open a resolved path beneath the checkout without following replacement links."""
    if not relative.parts:
        return None
    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    directory = os.open(root, directory_flags)
    try:
        for part in relative.parts[:-1]:
            child = os.open(part, directory_flags, dir_fd=directory)
            os.close(directory)
            directory = child
        mode = os.stat(relative.name, dir_fd=directory, follow_symlinks=False).st_mode
        if not stat.S_ISREG(mode):
            return None
        # Nonblocking open allows fstat to reject pipes without waiting for a writer.
        source = os.open(relative.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                         dir_fd=directory)
        try:
            if not stat.S_ISREG(os.fstat(source).st_mode):
                return None
            data = bytearray()
            while len(data) < _MAX_BYTES:
                chunk = os.read(source, _MAX_BYTES - len(data))
                if not chunk:
                    break
                data.extend(chunk)
            truncated = len(data) == _MAX_BYTES and os.fstat(source).st_size > _MAX_BYTES
            return bytes(data), truncated
        finally:
            os.close(source)
    finally:
        os.close(directory)


def _comment_text(
    line: str, syntax: _CommentSyntax, depth: int, *, partial: bool,
) -> tuple[list[str], int, bool]:
    """Return comment fragments, remaining block depth, and whether code begins."""
    comments: list[str] = []
    while line := line.lstrip(" \t\f\v"):
        if not depth:
            if line.startswith(syntax.line):
                if not partial:
                    comment = line[len(syntax.line):].rstrip(" \t")
                    # Some VHDL headers frame each line with padded comment delimiters.
                    if (syntax is _VHDL and len(comment) >= 4 and comment.endswith("--")
                            and not comment[-4:-2].strip(" \t")):
                        comment = comment[:-2]
                    comments.append(comment)
                return comments, depth, False
            if not syntax.boundary or not line.startswith(syntax.block_start):
                code_begins = not partial or not any(
                    token.startswith(line) for token in (syntax.line, syntax.block_start)
                )
                return comments, depth, code_begins
            depth = 1
            line = line[len(syntax.block_start):]
        assert syntax.boundary is not None
        boundary = syntax.boundary.search(line)
        if partial and boundary is None:
            break
        content = line[:boundary.start()] if boundary else line
        comments.append(content.lstrip().removeprefix("*"))
        if not boundary:
            break
        depth += -1 if boundary.group() == syntax.block_end else 1
        line = line[boundary.end():]
    return comments, depth, False


def _scan_prefix(data: bytes, syntax: _CommentSyntax, *, byte_limit: bool) -> SourceHeader:
    lines = data.splitlines(keepends=True)
    expressions: dict[str, None] = {}
    invalid = False
    depth = 0
    read_error = None
    for index, raw in enumerate(lines[:_MAX_LINES]):
        partial = byte_limit and index == len(lines) - 1 and not raw.endswith((b"\r", b"\n"))
        if index == 0:
            raw = raw.removeprefix(codecs.BOM_UTF8)
        try:
            line, _ = codecs.utf_8_decode(raw.rstrip(b"\r\n"), "strict", not partial)
        except UnicodeDecodeError:
            read_error = "invalid_utf8"
            break
        comments, depth, code_begins = _comment_text(line, syntax, depth, partial=partial)
        for comment in comments:
            comment = comment.lstrip()
            marker = _MARKER.match(comment)
            if marker is None:
                continue
            candidate = comment[marker.end():].strip()
            if not candidate:
                invalid = True
                continue
            try:
                expression = _spdx_licensing().parse(candidate, validate=True, strict=True)
                expressions[str(expression)] = None
            except (ExpressionError, RecursionError):
                invalid = True
        if code_begins:
            break
    else:
        if len(lines) > _MAX_LINES:
            read_error = "line_limit"
        elif byte_limit:
            read_error = "byte_limit"
        elif depth:
            read_error = "unterminated_block_comment"
    return SourceHeader(tuple(expressions), invalid, read_error)


def read_source_header(root: Path, path: str, language_override: str | None = None) -> SourceHeader | None:
    """Return bounded source-header evidence, or None for an unsupported source kind."""
    language = _SUFFIXES.get(Path(path).suffix.lower())
    if language_override is not None:
        language = language_override.lower()
    syntax = _LANGUAGES.get(language)
    if syntax is None:
        return None
    try:
        root = root.resolve(strict=True)
        resolved = (root / path).resolve()
        if not resolved.is_relative_to(root):
            return SourceHeader(read_error="outside_root")
        prefix = _read_prefix(root, resolved.relative_to(root))
    except FileNotFoundError:
        return SourceHeader(read_error="missing")
    except (OSError, RuntimeError, ValueError):
        return SourceHeader(read_error="unreadable")
    if prefix is None:
        return SourceHeader(read_error="not_regular_file")
    data, truncated = prefix
    return _scan_prefix(data, syntax, byte_limit=truncated)


def read_apache_notice(root: Path, path: str, language_override: str | None = None) -> bool:
    """Recognize only the complete ASF boilerplate in a leading C-style header.

    This is a declaration on one selected source, not a full license-document
    match. Copyright owner metadata may vary; every notice clause must match.
    """
    language = language_override.lower() if language_override else _SUFFIXES.get(Path(path).suffix.lower())
    if _LANGUAGES.get(language) is not _C_STYLE:
        return False
    try:
        root = root.resolve(strict=True)
        resolved = (root / path).resolve()
        if not resolved.is_relative_to(root):
            return False
        prefix = _read_prefix(root, resolved.relative_to(root))
    except (OSError, RuntimeError, ValueError):
        return False
    if prefix is None:
        return False
    data, truncated = prefix
    fragments: list[str] = []
    copyright_count = 0
    depth = 0
    code_seen = False
    for index, raw in enumerate(data.splitlines(keepends=True)[:_MAX_LINES]):
        partial = truncated and not raw.endswith((b"\r", b"\n"))
        if partial:
            return False
        if index == 0:
            raw = raw.removeprefix(codecs.BOM_UTF8)
        try:
            line = raw.rstrip(b"\r\n").decode("utf-8")
        except UnicodeDecodeError:
            return False
        comments, depth, code_begins = _comment_text(line, _C_STYLE, depth, partial=False)
        for comment in comments:
            value = comment.strip()
            if not value or set(value) <= {"/", "*", "-"}:
                continue
            if value.lower().startswith("copyright "):
                copyright_count += 1
            else:
                fragments.append(value)
        if code_begins:
            code_seen = True
            break
    return code_seen and copyright_count == 1 and " ".join(" ".join(fragments).split()) == _APACHE_NOTICE


def read_pinned_top_notice(root: Path, path: str, language_override: str | None = None) -> str | None:
    """Match complete, reviewed leading notices on a selected C-style top.

    Every comment fragment before code must match one complete notice,
    including metadata. Added restrictions or changed operative terms fail.
    """
    language = language_override.lower() if language_override else _SUFFIXES.get(Path(path).suffix.lower())
    if language == "vhdl" and path in _PINNED_VHDL_TOP_SOURCES:
        try:
            root = root.resolve(strict=True)
            resolved = (root / path).resolve(strict=True)
            if (not resolved.is_relative_to(root) or not resolved.is_file()
                    or resolved.stat().st_size > 4 * 1024 * 1024):
                return None
            digest, expression = _PINNED_VHDL_TOP_SOURCES[path]
            return expression if sha256(resolved.read_bytes()).hexdigest() == digest else None
        except (OSError, RuntimeError, ValueError):
            return None
    if _LANGUAGES.get(language) is not _C_STYLE:
        return None
    try:
        root = root.resolve(strict=True)
        resolved = (root / path).resolve()
        if not resolved.is_relative_to(root):
            return None
        prefix = _read_prefix(root, resolved.relative_to(root))
    except (OSError, RuntimeError, ValueError):
        return None
    if prefix is None:
        return None
    data, truncated = prefix
    fragments: list[str] = []
    depth = 0
    lines = data.splitlines(keepends=True)
    for index, raw in enumerate(lines[:_MAX_LINES]):
        if truncated and index == len(lines) - 1 and not raw.endswith((b"\r", b"\n")):
            return None
        if index == 0:
            raw = raw.removeprefix(codecs.BOM_UTF8)
        try:
            line = raw.rstrip(b"\r\n").decode("utf-8")
        except UnicodeDecodeError:
            return None
        comments, depth, code_begins = _comment_text(line, _C_STYLE, depth, partial=False)
        fragments.extend(value for comment in comments if (value := comment.strip()))
        if code_begins:
            if depth:
                return None
            return _PINNED_TOP_NOTICES.get(" ".join(" ".join(fragments).split()))
    return None
