"""Source-only checks for the pinned bounded FST reader."""

import ast
from dataclasses import replace
import hashlib
from pathlib import Path
import subprocess

import pytest

from src.fst_observation_reader import (
    CONVERTER_SHA256, MAX_VCD,
    parse_vcd, read_observation,
)
from src.observation_contract import Binding, Request, select_observation


ROOT = Path(__file__).resolve().parents[1]
FST = ROOT / "tests/fixtures/m2_parity_verilator.fst"
SOURCE_SHA256 = "c5ae5537ca8eebc339b1058ccc6719a87efe3c02a5c64b3d386e3b2fbd510baf"
FST_SHA256 = "150f3c945a6b3bcaeecdba1bd842ec31956128e2f683cd07f9ce30981977e308"
VCD_SHA256 = "0e8a436ffba406b279978ebd20380c2cc3cd6a825d91f117cc99c33bb8b28680"


def source_text():
    tree = ast.parse((ROOT / "tests/test_m2_cross_format_parity.py").read_text())
    return next(ast.literal_eval(node.value) for node in tree.body
                if isinstance(node, ast.Assign) and any(
                    isinstance(target, ast.Name) and target.id == "SV_CORE"
                    for target in node.targets))


def pair(index=None, time=5000, phase="settled-at-timestamp"):
    name = "internal_word" if index is None else f"words[{index}]"
    path = ("processorci_top.u_core.internal_word" if index is None else
            f"processorci_top.u_core.words.words[{index}]")
    live = f"processorci_top.u_core.{name}"
    identifier = {None: "-", 0: ".", 1: "/"}[index]
    logical = f"u_core.{name}"
    return (Request(logical, SOURCE_SHA256, time, phase, index, 8),
            Binding(logical, SOURCE_SHA256, index, 8, live, path, (identifier,), True))


def small_vcd():
    return (b"$timescale 1ps $end\n"
            b"$scope module processorci_top $end\n"
            b"$scope module u_core $end\n"
            b"$var logic 8 - internal_word [7:0] $end\n"
            b"$upscope $end\n$upscope $end\n$enddefinitions $end\n"
            b"#0\n$dumpvars\nb00000000 -\n$end\n#5000\nb10100011 -\n")


@pytest.mark.parametrize("time,values", ((5000, ("00000000", "00000000", "01010101")),
                                         (15000, ("10100011", "10100011", "01011100"))))
def test_pinned_fst_selects_six_settled_values(tmp_path, time, values):
    source = tmp_path / "parity_core.sv"
    source.write_text(source_text())
    assert hashlib.sha256(source.read_bytes()).hexdigest() == SOURCE_SHA256
    assert hashlib.sha256(FST.read_bytes()).hexdigest() == FST_SHA256
    for index, bits in zip((None, 0, 1), values):
        request, binding = pair(index, time)
        read = read_observation(request, binding, source, FST, SOURCE_SHA256, FST_SHA256, VCD_SHA256)
        assert read.reason is None
        candidate = read.candidate
        assert candidate is not None
        assert (candidate.bits, candidate.observed_path, candidate.element_ids,
                candidate.time_ticks, candidate.time_unit_ps_proofs,
                candidate.phase, candidate.phase_verified) == (
                    bits, binding.waveform_path, binding.waveform_element_ids,
                    time, (1,), "settled-at-timestamp", True)
        selected = select_observation(request, binding, (candidate,))
        assert (selected.selected_source, selected.bits, selected.known_mask) == (
            "waveform", bits, "11111111")
        readonly = select_observation(replace(request, phase="ReadOnly"), binding, (candidate,))
        assert readonly.selected_source == "unresolved"
        assert readonly.rejected[0].reason == "phase_mismatch"


@pytest.mark.parametrize("time,bits", ((5000, "00000000"), (15000, "10100011")))
def test_reader_uses_another_source_bound_vector_in_same_capture(tmp_path, time, bits):
    source = tmp_path / "parity_core.sv"
    source.write_text(source_text())
    path = "processorci_top.u_core.data_in"
    request = Request("u_core.data_in", SOURCE_SHA256, time,
                      "settled-at-timestamp", None, 8)
    binding = Binding(request.logical_path, SOURCE_SHA256, None, 8,
                      path, path, ("+",), True)
    read = read_observation(request, binding, source, FST,
                            SOURCE_SHA256, FST_SHA256, VCD_SHA256)
    assert read.reason is None and read.candidate is not None
    assert read.candidate.bits == bits
    selected = select_observation(request, binding, (read.candidate,))
    assert (selected.selected_source, selected.bits) == ("waveform", bits)


@pytest.mark.parametrize("old,new,reason", (
    (b"$timescale 1ps $end\n", b"", "missing_timescale"),
    (b"$timescale 1ps $end", b"$timescale 1ps $end $timescale 1ps $end", "conflicting_timescale"),
    (b"internal_word", b"absent_word", "missing_path"),
    (b"$upscope $end\n$upscope", b"$var logic 8 / internal_word [7:0] $end\n$upscope $end\n$upscope", "duplicate_path"),
    (b"$upscope $end\n$upscope", b"$var logic 8 - other [7:0] $end\n$upscope $end\n$upscope", "duplicate_identifier"),
    (b"logic 8 - internal_word", b"logic 7 - internal_word", "width_mismatch"),
    (b"[7:0]", b"[6:0]", "width_mismatch"),
    (b"b00000000 -\n$end", b"$end", "missing_value"),
    (b"b00000000 -", b"b0000000X -", "invalid_bits"),
    (b"$enddefinitions $end", b"$enddefinitions", "malformed_vcd"),
    (b"b10100011 -", b"b10100011 -\nb10100011 -", "ambiguous_events"),
))
def test_synthetic_vcd_rejections(old, new, reason):
    request, binding = pair()
    data = small_vcd().replace(old, new)
    if reason == "missing_value":
        data = data.replace(b"b10100011 -\n", b"")
    result = parse_vcd(data, request, binding)
    assert result.candidate is None and result.reason == reason


def test_identifier_index_and_missing_time():
    request, binding = pair()
    assert parse_vcd(small_vcd(), request, replace(binding, waveform_element_ids=("/",))).reason == "identifier_mismatch"
    assert parse_vcd(small_vcd(), replace(request, index=2), binding).reason == "index_mismatch"
    assert parse_vcd(small_vcd(), replace(request, time_ps=-1), binding).reason == "time_mismatch"


def test_value_only_after_requested_time_is_not_visibility():
    request, binding = pair(time=5000)
    data = small_vcd().replace(b"b00000000 -\n", b"").replace(b"#5000\n", b"#10000\n")
    assert parse_vcd(data, request, binding).reason == "missing_value"


def test_hashes_converter_and_limits(tmp_path, monkeypatch):
    source = tmp_path / "source.sv"
    source.write_text(source_text())
    request, binding = pair()
    read = lambda: read_observation(request, binding, source, FST, SOURCE_SHA256, FST_SHA256, VCD_SHA256)
    source.write_bytes(b"wrong")
    assert read().reason == "source_hash_mismatch"
    source.write_text(source_text())
    changed_fst = tmp_path / "changed.fst"
    changed_fst.write_bytes(b"wrong")
    assert read_observation(request, binding, source, changed_fst, SOURCE_SHA256, FST_SHA256, VCD_SHA256).reason == "fst_hash_mismatch"
    assert read_observation(request, binding, source, FST, SOURCE_SHA256, "0" * 64, VCD_SHA256).reason == "fst_hash_mismatch"
    assert read_observation(request, binding, source, FST, SOURCE_SHA256, FST_SHA256, "0" * 64).reason == "unsupported_conversion"
    monkeypatch.setattr("src.fst_observation_reader.CONVERTER_SHA256", "0" * 64)
    assert read().reason == "unsupported_converter"
    monkeypatch.setattr("src.fst_observation_reader.CONVERTER_SHA256", CONVERTER_SHA256)
    monkeypatch.setattr("src.fst_observation_reader.MAX_FST", 1)
    assert read().reason == "input_size_limit"
    assert parse_vcd(b"x" * (MAX_VCD + 1), request, binding).reason == "output_size_limit"


@pytest.mark.parametrize("pins", (
    ("", FST_SHA256, VCD_SHA256),
    (SOURCE_SHA256, "bad", VCD_SHA256),
    (SOURCE_SHA256, FST_SHA256, VCD_SHA256.upper()),
))
def test_noncanonical_caller_pins_fail_closed(tmp_path, pins):
    source = tmp_path / "source.sv"
    source.write_text(source_text())
    request, binding = pair()
    result = read_observation(request, binding, source, FST, *pins)
    assert result.candidate is None and result.reason == "invalid_pin"


def test_converter_failure_and_timeout(tmp_path, monkeypatch):
    source = tmp_path / "source.sv"
    source.write_text(source_text())
    request, binding = pair()
    def fail(*args, **kwargs):
        return subprocess.CompletedProcess(args[0], 1)
    monkeypatch.setattr(subprocess, "run", fail)
    assert read_observation(request, binding, source, FST, SOURCE_SHA256, FST_SHA256, VCD_SHA256).reason == "converter_failed"
    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired(args[0], 5)
    monkeypatch.setattr(subprocess, "run", timeout)
    assert read_observation(request, binding, source, FST, SOURCE_SHA256, FST_SHA256, VCD_SHA256).reason == "converter_timeout"
    def truncated(*args, **kwargs):
        kwargs["stdout"].write(small_vcd())
        return subprocess.CompletedProcess(args[0], 0)
    monkeypatch.setattr(subprocess, "run", truncated)
    assert read_observation(request, binding, source, FST, SOURCE_SHA256, FST_SHA256, VCD_SHA256).reason == "unsupported_conversion"
