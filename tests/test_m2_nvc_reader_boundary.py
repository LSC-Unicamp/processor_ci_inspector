"""Source-only boundary checks on the committed native NVC FST."""

import ast
from dataclasses import replace
import hashlib
from pathlib import Path
import re
import resource
import subprocess
import tempfile

import pytest

from src.fst_observation_reader import parse_vcd, read_observation
from src.observation_contract import Binding, Request

ROOT = Path(__file__).resolve().parents[1]
FST = ROOT / "tests/fixtures/m2_parity_nvc.fst"
PARITY = ROOT / "tests/test_m2_cross_format_parity.py"
FST_HASH = "ceaf59ecd89a0a14f1cbab0f65412aa2b9bd38652afdde77c2d3fe3ed064cdc3"
CONVERTER_HASH = "727e1d46c9e0163a2e9fe393dfaab5b73f13915d98d433ffbfc3456ba678c622"
VCD_HASH = "91b0ebb2eaaa9cd3ecb3c7ab3fbbdf546fcd039b19baa5437015efe07aabacfe"
CORE_HASH = "34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0"
WRAPPER_HASH = "f6e9da8e0522937d504606e5273360d8b85b9ba11d5c7e6fee5608533fb15284"
DECLARATIONS = (
    ("processorci_top.sys_clk", "!", 1),
    ("processorci_top.sys_rst", '"', 1),
    ("processorci_top.data_in[7:0]", "#", 8),
    ("processorci_top.data_out[7:0]", "$", 8),
    ("processorci_top.u_core.clk", "!", 1),
    ("processorci_top.u_core.rst", '"', 1),
    ("processorci_top.u_core.data_in[7:0]", "#", 8),
    ("processorci_top.u_core.data_out[7:0]", "%", 8),
    ("processorci_top.u_core.internal_word[7:0]", "&", 8),
    ("processorci_top.u_core.words[0][7:0]", "'", 8),
    ("processorci_top.u_core.words[1][7:0]", "(", 8),
    ("processorci_top.u_core.sentinel[7:0]", ")", 8),
)
SAMPLES = {
    5_000_000: {"!": "1", '"': "1", "#": "00000000", "$": "00000000",
                "%": "00000000", "&": "00000000", "'": "00000000",
                "(": "01010101", ")": "UUUUUUUU"},
    15_000_000: {"!": "1", '"': "0", "#": "10100011", "$": "10100011",
                 "%": "10100011", "&": "10100011", "'": "10100011",
                 "(": "01011100", ")": "UUUUUUUU"},
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def source(name):
    tree = ast.parse(PARITY.read_text())
    return next(ast.literal_eval(node.value) for node in tree.body
                if isinstance(node, ast.Assign) and any(
                    isinstance(target, ast.Name) and target.id == name
                    for target in node.targets)).encode()


def pair(index=None):
    name = "internal_word" if index is None else f"words[{index}]"
    path = f"processorci_top.u_core.{name}[7:0]"
    ident = {None: "&", 0: "'", 1: "("}[index]
    logical = f"u_core.{name}"
    request = Request(logical, CORE_HASH, 5000, "settled-at-timestamp", index, 8)
    # Fixture-only map: True is supplied by this test, not proven by the reader.
    binding = Binding(logical, CORE_HASH, index, 8, f"processorci_top.u_core.{name}",
                      path, (ident,), True)
    return request, binding


@pytest.fixture(scope="module")
def converted():
    assert FST.stat().st_size == 492 and digest(FST.read_bytes()) == FST_HASH
    converter = Path("/usr/bin/fst2vcd")
    assert digest(converter.read_bytes()) == CONVERTER_HASH
    assert digest(source("VHDL_CORE")) == CORE_HASH
    assert digest(source("VHDL_WRAPPER")) == WRAPPER_HASH
    with tempfile.TemporaryFile() as output:
        def limit_output():
            resource.setrlimit(resource.RLIMIT_FSIZE, (16384, 16384))
        run = subprocess.run((str(converter), str(FST)), stdout=output,
                             stderr=subprocess.DEVNULL, timeout=5,
                             check=False, preexec_fn=limit_output)
        assert run.returncode == 0 and output.tell() <= 16384
        output.seek(0)
        data = output.read(16385)
    assert len(data) == 877 and digest(data) == VCD_HASH
    return data


def audit(data):
    """Test-only exact inventory; intentionally does not normalize VCD for the reader."""
    text = data.decode("ascii")
    assert text.endswith("\n")
    assert re.findall(r"\$timescale\s+(\S+)\s+\$end", text) == ["1fs"]
    scopes = []
    declarations = []
    events = []
    tick = None
    for line in text.splitlines():
        match = re.fullmatch(r"\$scope (\S+) (\S+) \$end", line)
        if match:
            assert match[1] == "vhdl_architecture"
            scopes.append(match[2])
            continue
        if line == "$upscope $end":
            scopes.pop()
            continue
        match = re.fullmatch(r"\$var (\S+) (\d+) (\S+) (\S+) \$end", line)
        if match:
            assert match[1] == "logic" and scopes
            declarations.append((".".join((*scopes, match[4])), match[3], int(match[2])))
            continue
        if re.fullmatch(r"#\d+", line):
            tick = int(line[1:])
            continue
        match = re.fullmatch(r"b([01UXZWLH-]+) (\S+)", line)
        if match:
            assert tick is not None
            events.append((tick, match[2], match[1]))
            continue
        match = re.fullmatch(r"([01UXZWLH-])(.+)", line)
        if match:
            assert tick is not None
            events.append((tick, match[2], match[1]))
    assert not scopes
    assert tuple(declarations) == DECLARATIONS
    assert len({path for path, _, _ in declarations}) == len(declarations)
    assert [(path, ident) for path, ident, _ in declarations if ident in ('!', '"', '#')] == [
        ("processorci_top.sys_clk", "!"), ("processorci_top.sys_rst", '"'),
        ("processorci_top.data_in[7:0]", "#"),
        ("processorci_top.u_core.clk", "!"), ("processorci_top.u_core.rst", '"'),
        ("processorci_top.u_core.data_in[7:0]", "#")]
    assert dict((path, ident) for path, ident, _ in declarations)["processorci_top.u_core.words[0][7:0]"] != dict(
        (path, ident) for path, ident, _ in declarations)["processorci_top.u_core.words[1][7:0]"]
    for sample_tick, expected in SAMPLES.items():
        latest = {}
        for event_tick, ident, bits in events:
            if event_tick <= sample_tick:
                latest[ident] = bits
        assert latest == expected
    assert (0, ")", "UUUUUUUU") in events
    return declarations, events


def test_exact_nvc_inventory(converted):
    declarations, events = audit(converted)
    assert len(declarations) == 12
    assert {tick for tick, _, _ in events} == {0, 5_000_000, 10_000_000, 15_000_000}


def test_pinned_reader_after_nvc_extension(converted, tmp_path):
    request, binding = pair()
    core = tmp_path / "parity_core.vhd"
    core.write_bytes(source("VHDL_CORE"))
    result = read_observation(request, binding, core, FST, CORE_HASH, FST_HASH, VCD_HASH)
    assert result.reason is None and result.candidate is not None
    assert result.candidate.bits == "00000000"
    assert result.candidate.time_ticks == 5_000_000
    assert result.candidate.time_unit_fs_proofs == (1,)
    assert parse_vcd(converted, request, binding).candidate == result.candidate
    assert parse_vcd(converted.replace(b"vhdl_architecture", b"module"),
                     request, binding).reason == "width_mismatch"
    # The later NVC extension accepts the measured embedded range and index.
    indexed_request, indexed_binding = pair(0)
    indexed = parse_vcd(converted, indexed_request, indexed_binding)
    assert indexed.reason is None and indexed.candidate is not None
    assert indexed.candidate.bits == "00000000"
    assert indexed.candidate.element_ids == ("'",)


@pytest.mark.parametrize("old,new", (
    (b"internal_word[7:0]", b"absent_word[7:0]"),
    (b"logic 8 & internal_word", b"logic 8 + internal_word"),
    (b"$var logic 8 & internal_word[7:0] $end", b"$var logic 8 & internal_word[7:0] $end\n$var logic 8 & internal_word[7:0] $end"),
    (b"$var logic 8 ( words[1][7:0]", b"$var logic 8 ' words[1][7:0]"),
    (b"#5000000\n", b"#6000000\n"),
    (b"b01010101 (\n", b"b00000000 (\n"),
    (b"b10100011 &\n", b"b00000000 &\n"),
    (b"bUUUUUUUU )\n", b"b00000000 )\n"),
))
def test_pure_changed_vcd_fails_inventory(converted, old, new):
    assert converted.count(old) == 1
    with pytest.raises(AssertionError):
        audit(converted.replace(old, new, 1))


def test_wrong_hashes_fail_before_selection(converted, tmp_path, monkeypatch):
    request, binding = pair()
    core = tmp_path / "parity_core.vhd"
    core.write_bytes(source("VHDL_CORE"))
    core.write_bytes(b"wrong")
    assert read_observation(request, binding, core, FST, CORE_HASH, FST_HASH, VCD_HASH).reason == "source_hash_mismatch"
    core.write_bytes(source("VHDL_CORE"))
    changed_fst = tmp_path / "changed.fst"
    changed_fst.write_bytes(b"wrong")
    assert read_observation(request, binding, core, changed_fst, CORE_HASH, FST_HASH, VCD_HASH).reason == "fst_hash_mismatch"
    monkeypatch.setattr("src.fst_observation_reader.CONVERTER_SHA256", "0" * 64)
    assert read_observation(request, binding, core, FST, CORE_HASH, FST_HASH, VCD_HASH).reason == "unsupported_converter"
    monkeypatch.setattr("src.fst_observation_reader.CONVERTER_SHA256", CONVERTER_HASH)
    def replay(args, **kwargs):
        kwargs["stdout"].write(converted)
        return subprocess.CompletedProcess(args, 0)
    monkeypatch.setattr(subprocess, "run", replay)
    assert read_observation(request, binding, core, FST, CORE_HASH, FST_HASH, "0" * 64).reason == "unsupported_conversion"
