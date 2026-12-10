"""Bounded SPDX extraction from leading configured-source comments."""

import os

import pytest

from src import license_headers
from src.license_headers import SourceHeader, read_source_header


@pytest.mark.parametrize(("name", "source", "expected"), [
    ("core.v", "// SPDX-License-Identifier: MIT\nmodule core;\n", "MIT"),
    ("core.SV", "/* SPDX-License-Identifier: Apache-2.0 */ module core;\n", "Apache-2.0"),
    ("defs.vh", "// SPDX-License-Identifier: ISC\n`define WIDTH 4\n", "ISC"),
    ("defs.svh", "// SPDX-License-Identifier: MIT\n`define WIDTH 4\n", "MIT"),
    ("core.vhd", "-- SPDX-License-Identifier: BSD-3-Clause                        --\r\nentity core is\r\n",
     "BSD-3-Clause"),
    ("core.vhdl", "/*\n * SPDX-License-Identifier: ISC\n */\nentity core is\n", "ISC"),
    ("Core.scala", "/**\n * SPDX-License-Identifier: MIT\n */\nclass Core\n", "MIT"),
    ("core.py", "#!/usr/bin/env python3\n\n# SPDX-License-Identifier: MIT\nfrom myhdl import block\n", "MIT"),
    ("Core.bsv", "// SPDX-License-Identifier: BSD-2-Clause\npackage Core;\n", "BSD-2-Clause"),
    ("Core.bs", "{-\n  SPDX-License-Identifier: ISC\n-}\npackage Core where\n", "ISC"),
])
def test_supported_leading_comments(tmp_path, name, source, expected):
    (tmp_path / name).write_text(source, encoding="utf-8")
    assert read_source_header(tmp_path, name) == SourceHeader((expected,))


def test_language_override_and_utf8_bom(tmp_path):
    path = tmp_path / "core.rtl"
    path.write_text("\ufeff-- SPDX-License-Identifier: MIT\nentity core is\n", encoding="utf-8")

    assert read_source_header(tmp_path, path.name) is None
    assert read_source_header(tmp_path, path.name, "vhdl") == SourceHeader(("MIT",))
    assert read_source_header(tmp_path, path.name, "systemverilog") == SourceHeader()


@pytest.mark.parametrize(("name", "source"), [
    ("core.sv", '// See SPDX-License-Identifier: Apache-2.0\n'
                '// SPDX-License-Identifier names the field in our headers.\n'
                '/* Notes about SPDX-License-Identifier: MIT */\n'
                'localparam string TEXT = "// SPDX-License-Identifier: ISC";\n'
                '// SPDX-License-Identifier: BSD-3-Clause\n'),
    ("core.vhd", '-- Notes about SPDX-License-Identifier: ISC\n'
                 'constant banner : string := "-- SPDX-License-Identifier: ISC";\n'
                 'entity core is -- SPDX-License-Identifier: MIT\n'
                 '-- SPDX-License-Identifier: Apache-2.0\n'),
    ("core.vhd", 'entity core is -- SPDX-License-Identifier: MIT\n'),
    ("core.py", '# Notes about SPDX-License-Identifier: Apache-2.0\n'
                '"""\n# SPDX-License-Identifier: MIT\n"""\n'
                '# SPDX-License-Identifier: ISC\n'),
    ("Core.scala", '/* Copyright */ val text = """\n'
                   '// SPDX-License-Identifier: MIT\n"""\n'
                   'class Core // SPDX-License-Identifier: ISC\n'),
])
def test_irrelevant_mentions_and_comments_after_code(tmp_path, name, source):
    (tmp_path / name).write_text(source, encoding="utf-8")
    assert read_source_header(tmp_path, name) == SourceHeader()


@pytest.mark.parametrize(("name", "source"), [
    ("Core.scala", "/* outer /* inner */\n * SPDX-License-Identifier: MIT\n */ class Core\n"),
    ("Core.bs", "{- outer {- inner -}\n SPDX-License-Identifier: MIT\n -} package Core where\n"),
])
def test_nested_block_comments(tmp_path, name, source):
    (tmp_path / name).write_text(source, encoding="utf-8")
    assert read_source_header(tmp_path, name) == SourceHeader(("MIT",))


def test_keeps_distinct_valid_expressions_alongside_invalid_declarations(tmp_path):
    name = "core.sv"
    (tmp_path / name).write_text(
        "// SPDX-License-Identifier: MIT AND (Apache-2.0 OR BSD-3-Clause)\n"
        "// SPDX-License-Identifier: UNKNOWN-LICENSE\n"
        "/* SPDX-License-Identifier: Apache-2.0 WITH SHL-2.1 */"
        " /* SPDX-License-Identifier: MIT AND (Apache-2.0 OR BSD-3-Clause) */\n"
        "// SPDX-License-Identifier:\n"
        "// SPDX-License-Identifier: MIT WITH BSD-3-Clause\n"
        "module core;\n",
        encoding="utf-8",
    )
    assert read_source_header(tmp_path, name) == SourceHeader(
        ("MIT AND (Apache-2.0 OR BSD-3-Clause)", "Apache-2.0 WITH SHL-2.1"), invalid=True,
    )


@pytest.mark.parametrize("declaration", [
    "SPDX-License-Identifier: UNKNOWN-LICENSE", "SPDX-License-Identifier:",
    "SPDX-License-Identifier: MIT WITH BSD-3-Clause",
    "SPDX-License-Identifier: MIT trailing text", "SPDX-License-Identifier: MIT OR",
])
def test_invalid_declarations(tmp_path, declaration):
    (tmp_path / "core.sv").write_text(f"// {declaration}\n", encoding="utf-8")
    assert read_source_header(tmp_path, "core.sv") == SourceHeader(invalid=True)


def test_rooted_paths(tmp_path):
    root = tmp_path / "checkout"
    root.mkdir()
    external = tmp_path / "external.sv"
    external.write_text("// SPDX-License-Identifier: BSD-3-Clause\n", encoding="utf-8")
    (root / "external.sv").symlink_to(external)
    (root / "outside").symlink_to(tmp_path, target_is_directory=True)
    (root / "actual.sv").write_text("// SPDX-License-Identifier: MIT\n", encoding="utf-8")
    (root / "inside.sv").symlink_to("actual.sv")

    for path in ("../external.sv", "external.sv", "outside/external.sv", str(external)):
        assert read_source_header(root, path) == SourceHeader(read_error="outside_root")
    assert read_source_header(root, "inside.sv") == SourceHeader(("MIT",))
    assert read_source_header(root, "missing.sv") == SourceHeader(read_error="missing")


def test_non_regular_sources(tmp_path):
    (tmp_path / "folder.sv").mkdir()
    os.mkfifo(tmp_path / "pipe.sv")

    for path in ("folder.sv", "pipe.sv"):
        assert read_source_header(tmp_path, path) == SourceHeader(read_error="not_regular_file")


def test_unreadable_source(tmp_path, monkeypatch):
    (tmp_path / "core.sv").touch()
    original_open = os.open

    def deny_source(path, flags, **kwargs):
        if path == "core.sv":
            raise PermissionError(path)
        return original_open(path, flags, **kwargs)

    monkeypatch.setattr(license_headers.os, "open", deny_source)
    assert read_source_header(tmp_path, "core.sv") == SourceHeader(read_error="unreadable")


def test_invalid_utf8_and_unterminated_block_keep_prior_evidence(tmp_path):
    source = tmp_path / "core.sv"
    valid = b"// SPDX-License-Identifier: MIT\n"
    source.write_bytes(valid + b"// \xff\n")
    assert read_source_header(tmp_path, source.name) == SourceHeader(("MIT",), read_error="invalid_utf8")

    source.write_bytes(valid + b"/* unclosed\n")
    assert read_source_header(tmp_path, source.name) == SourceHeader(
        ("MIT",), read_error="unterminated_block_comment",
    )


def test_line_bound_preserves_known_declarations(tmp_path):
    source = tmp_path / "core.sv"
    known = "// SPDX-License-Identifier: MIT\n"
    hidden = "// SPDX-License-Identifier: Apache-2.0\n"
    source.write_text(known + "\n" * 99 + hidden, encoding="utf-8")
    assert read_source_header(tmp_path, source.name) == SourceHeader(("MIT",), read_error="line_limit")

    source.write_text("\n" * 99 + known, encoding="utf-8")
    assert read_source_header(tmp_path, source.name) == SourceHeader(("MIT",))


def test_byte_bound_does_not_use_partial_declaration(tmp_path):
    source = tmp_path / "core.sv"
    header = b"// SPDX-License-Identifier: ISC\n"
    declaration = b"// SPDX-License-Identifier: MIT"
    prefix = header.ljust(16 * 1024 - len(declaration), b" ") + declaration
    source.write_bytes(prefix + b" OR Apache-2.0\n")
    assert read_source_header(tmp_path, source.name) == SourceHeader(("ISC",), read_error="byte_limit")

    source.write_bytes(prefix)
    assert read_source_header(tmp_path, source.name) == SourceHeader(("ISC", "MIT"))


def test_large_source_with_early_code_is_complete(tmp_path):
    source = tmp_path / "core.sv"
    source.write_bytes(b"/* SPDX-License-Identifier: MIT */ module " + b"x" * (32 * 1024))
    assert read_source_header(tmp_path, source.name) == SourceHeader(("MIT",))


def test_byte_bound_keeps_closed_block_before_incomplete_utf8(tmp_path):
    source = tmp_path / "core.sv"
    header = b"/* SPDX-License-Identifier: MIT */ /* "
    source.write_bytes(header.ljust(16 * 1024 - 1, b" ") + "ñ */".encode())
    assert read_source_header(tmp_path, source.name) == SourceHeader(("MIT",), read_error="byte_limit")
