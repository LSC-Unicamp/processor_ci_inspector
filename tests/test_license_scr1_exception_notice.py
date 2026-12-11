"""SCR1 needs the exact project notice, official exception and selected top."""

import json
from gzip import decompress
from hashlib import sha256
from pathlib import Path

from src.hdl_discovery import discover_source_hdl
from src.license_discovery import discover_licenses


FIXTURES = Path(__file__).resolve().parent / "fixtures/scr1_license"
EXCEPTION = Path(__file__).resolve().parents[1] / "src/license_exception_reference/spdx-shl-2.0.txt.gz"
TOP = "src/core/scr1_core_top.sv"
SPECIAL = {
    TOP: ("top.sv.gz", "27f06641ee2a04fdbc38ad93ba0e19f2153398c8ec00101b5500bfcd368a11a4"),
    "src/core/scr1_tapc.sv": ("tapc.sv.gz", "f350b38e89f974a750117769009d5409d1fefd7f304f6369256e262adbfea937"),
    "src/core/pipeline/scr1_pipe_hdu.sv": (
        "hdu.sv.gz", "a351ff7e50b9cf2d42887338ff779fcc044d28b5062ce9ba9c70ddf4f2d0b5e6"),
}


def _fixture(root):
    for path, name, digest in (
        ("LICENSE", "license.gz", "6823a19d8397f32c94d1197c0b1e917d93d5f2efdfcb10ef0deb6afd9bc15da7"),
        ("README.md", "readme.md.gz", "18eeb2fa460c0e6d4aea6c4015d51c62e315a9a87d1738f0b6c5a281c5259596"),
    ):
        body = decompress((FIXTURES / name).read_bytes())
        assert sha256(body).hexdigest() == digest
        (root / path).write_bytes(body)
    paths = json.loads((FIXTURES / "source_paths.json").read_text())
    assert len(paths) == 21
    assert sha256("\n".join(paths).encode()).hexdigest() == "068bd06f69152546b8bb391894fd5b62437d1ae5d9c900366ce8f9138941b860"
    for path in paths:
        file = root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        if path in SPECIAL:
            name, digest = SPECIAL[path]
            body = decompress((FIXTURES / name).read_bytes())
            assert sha256(body).hexdigest() == digest
            file.write_bytes(body)
        else:
            file.write_text("// dependency\n", encoding="utf-8")
    return paths


def _result(root, paths):
    hdl = discover_source_hdl(root, top="scr1_core_top", sources=paths,
                              overrides={}, original_sources=None, generated=False)
    result = discover_licenses(root, None, hdl, fallback_sources={"rtl_files": paths})
    return hdl, result


def test_pinned_scr1_combines_project_notice_and_whole_official_exception(tmp_path):
    paths = _fixture(tmp_path)
    official = decompress(EXCEPTION.read_bytes())
    assert sha256(official).hexdigest() == "0d4bb5faca4b9bb1b22a56369bc7f3380a8ee5a2d228f0ebcd2fe95d8b10a62f"
    source = (tmp_path / "LICENSE").read_bytes().decode("utf-8-sig")
    assert " ".join(source.split()) == " ".join(official.decode().split())
    hdl, result = _result(tmp_path, paths)
    assert hdl["main_hdl"] == "SystemVerilog"
    assert hdl["hdl_evidence"]["paths"] == [TOP]
    assert result["main_license"] == "Apache-2.0 WITH SHL-2.0"
    assert result["license_evidence"]["method"] == "pinned_project_exception_notice"
    assert result["license_evidence"]["paths"] == ["LICENSE", "README.md", TOP]
    assert result["license_evidence"]["project_exception"]["official_exception_sha256"] == sha256(official).hexdigest()


def test_changed_exception_notice_or_top_fails_closed(tmp_path):
    paths = _fixture(tmp_path)
    for relative, old, new in (
        ("LICENSE", b"perpetual, worldwide", b"temporary, worldwide"),
        ("README.md", b"Open sourced under SHL-license", b"Open sourced under another license"),
        (TOP, b"See LICENSE for details", b"See OTHER for details"),
    ):
        file = tmp_path / relative
        original = file.read_bytes()
        assert old in original
        file.write_bytes(original.replace(old, new, 1))
        assert _result(tmp_path, paths)[1]["main_license"] is None
        file.write_bytes(original)


def test_changed_comment_encoding_or_competing_top_fails_closed(tmp_path):
    paths = _fixture(tmp_path)
    comment = tmp_path / "src/core/scr1_tapc.sv"
    original = comment.read_bytes()
    comment.write_bytes(original + b"\n// different bytes\n")
    assert _result(tmp_path, paths)[0]["hdl_status"] == "unresolved"
    comment.write_bytes(original)
    duplicate = tmp_path / paths[0]
    original = duplicate.read_bytes()
    duplicate.write_text("module scr1_core_top; endmodule\n", encoding="utf-8")
    assert _result(tmp_path, paths)[0]["hdl_status"] == "unresolved"
    assert _result(tmp_path, paths)[1]["main_license"] is None
    duplicate.write_bytes(original)
