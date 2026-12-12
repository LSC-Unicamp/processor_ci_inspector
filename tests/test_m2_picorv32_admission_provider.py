"""One pinned PicoRV32 source, live, and trace composition boundary."""

from dataclasses import replace
import hashlib
import json
from pathlib import Path
import re

import pytest

from src.observation_binding_admission import (
    LivePath, Pins, ReviewedIdentity, SourceSelection, TraceDeclaration,
    admit_binding,
)
from src.observation_contract import Candidate, Request, select_observation
from src.observation_provider import FstCapture, observe
from src.fst_observation_reader import ReaderResult


ROOT = Path(__file__).resolve().parents[1]
CORE = Path("/home/gabcro/Code/Processor_CI/RV-Bench/cores/picorv32/picorv32.v")
WRAPPER = Path("/home/gabcro/Code/Processor_CI/wrappers/picorv32.sv")
FIXTURES = ROOT / "tests/fixtures"
SOURCE_HASH = "0836050971b3c6cdd28ac3b1e5719a67fb645161912bef1e472e63995ceb0622"
WRAPPER_HASH = "a65ce8b18ab0bfc84589ae9e6f52f7678566c2d45f6c423ca89ef5dc3f8d8bae"
EXCERPT_HASH = "86d537d62b1b38b53d711b554d29c85947e1d222d97225e7cf77a8ea77767774"
FST_HASH = "3f2457504fd6777782cdfa0efe02828e5b8ae061ecc576c6a0d246f31d20fbe6"
LIVE_HASH = "1eed9a0716b45043cfa90762a7e7bb79b03356001a8217f88f369d16f0cae9e1"
VCD_HASH = "f5393f2708564d1a800b3a2454b95f57e71f8be3adf4d387b506f190dd03a6a0"
LOGICAL = "Processor.mem_addr"
PATH = "processorci_top.Processor.mem_addr"
INSTANCE = "processorci_top.Processor"
BITS = {34002: "0" * 32, 52005: "0" * 29 + "100"}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def checked_bytes(path, expected, size=None):
    raw = path.read_bytes()
    assert digest(raw) == expected
    if size is not None:
        assert len(raw) == size
    return raw


def inspect(core, wrapper, excerpt, vcd, live):
    """Review actual declarations and independently attributed live rows first."""
    assert len(re.findall(rb"\boutput\s+reg\s+\[31:0\]\s+mem_addr\s*,", core)) == 1
    assert len(re.findall(rb"\bpicorv32\s+Processor\s*\(", wrapper)) == 1
    assert len(re.findall(rb"\.mem_addr\s*\(\s*core_addr\s*\)", wrapper)) == 1
    data = json.loads(excerpt)
    assert data["pins"]["core_top"] == SOURCE_HASH
    assert data["pins"]["wrapper"] == WRAPPER_HASH
    assert data["artifacts"]["dump.fst"] == {"sha256": FST_HASH, "size": 4185}
    assert data["artifacts"]["dump.vcd"] == {"sha256": VCD_HASH, "size": 20520}
    assert data["artifacts"]["live.jsonl"] == {"sha256": LIVE_HASH, "size": 3241}
    assert [f["sample_time_ps"] for f in data["accepted_fetches"]] == [34002, 52005]

    scopes = []
    declarations = []
    for line in vcd.decode("ascii").splitlines():
        fields = line.split()
        if fields[:1] == ["$scope"]:
            scopes.append(fields[2])
        elif fields[:1] == ["$upscope"]:
            scopes.pop()
        elif fields[:1] == ["$var"]:
            declarations.append((".".join(scopes + [fields[4]]), fields[2], fields[3],
                                 fields[5] if len(fields) > 6 else None))
        elif fields[:1] == ["$enddefinitions"]:
            break
    selected = [row for row in declarations if row[0] == PATH]
    assert selected == [(PATH, "32", "D", "[31:0]")]
    assert len([row for row in declarations if row[2] == "D"]) == 1
    assert data["selected_declaration"] == {"path": PATH, "width": 32,
                                             "id": "D", "range": "[31:0]"}
    assert [(r["time_ps"], r["id"], r["bits"]) for r in data["waveform_checkpoints"]] == [
        (time, "D", bits) for time, bits in BITS.items()]

    rows = [json.loads(line) for line in live.splitlines()]
    samples = [r for r in rows if r.get("kind") == "live"]
    assert len(samples) == 2
    assert [(r["time_ps"], r["bits"]) for r in samples] == list(BITS.items())
    for row in samples:
        assert (row["path"], row["instance_path"], row["instance_count"],
                row["range"], row["width"], row["phase"], row["known_mask"]) == (
                    PATH, INSTANCE, 1, "[31:0]", 32, "ReadOnly", "1" * 32)
    assert data["live"] == samples
    return data, samples


def evidence():
    core = checked_bytes(CORE, SOURCE_HASH, 94657)
    wrapper = checked_bytes(WRAPPER, WRAPPER_HASH)
    excerpt = checked_bytes(FIXTURES / "m2_picorv32_clocked_reset_excerpt.json", EXCERPT_HASH)
    vcd = checked_bytes(FIXTURES / "m2_picorv32_clocked_reset.vcd", VCD_HASH, 20520)
    checked_bytes(FIXTURES / "m2_picorv32_clocked_reset.fst", FST_HASH, 4185)
    live = checked_bytes(FIXTURES / "m2_picorv32_clocked_reset_live.jsonl", LIVE_HASH, 3241)
    data, samples = inspect(core, wrapper, excerpt, vcd, live)
    pins = Pins(SOURCE_HASH, WRAPPER_HASH, LIVE_HASH, FST_HASH, EXCERPT_HASH, "fst")
    source = SourceSelection(LOGICAL, SOURCE_HASH, WRAPPER_HASH, INSTANCE, "mem_addr", None, 32)
    live_path = LivePath(LOGICAL, SOURCE_HASH, WRAPPER_HASH, LIVE_HASH,
                         EXCERPT_HASH, PATH, None, 32)
    trace = TraceDeclaration(LOGICAL, SOURCE_HASH, WRAPPER_HASH, LIVE_HASH, FST_HASH,
                             EXCERPT_HASH, "fst", PATH, ("D",), None, 32)
    review = ReviewedIdentity(True, True, LOGICAL, INSTANCE, "mem_addr", None,
                              32, PATH, PATH, ("D",))
    return data, samples, pins, (source,), (live_path,), (trace,), review


def admit(pins, sources, lives, traces, review):
    return admit_binding(LOGICAL, None, 32, pins, sources, lives, traces, review)


def test_exact_admission_and_bounded_provider(monkeypatch):
    _, samples, pins, sources, lives, traces, review = evidence()
    admitted = admit(pins, sources, lives, traces, review)
    assert admitted.reason is None
    binding = admitted.binding
    assert binding is not None and binding.source_verified
    assert (binding.logical_path, binding.live_path, binding.waveform_path,
            binding.waveform_element_ids, binding.width) == (LOGICAL, PATH, PATH, ("D",), 32)
    capture = FstCapture(CORE, FIXTURES / "m2_picorv32_clocked_reset.fst",
                         SOURCE_HASH, FST_HASH, VCD_HASH)
    request = Request(LOGICAL, SOURCE_HASH, 34002, "settled-at-timestamp", None, 32)
    # The real conversion is covered by test_m2_picorv32_fst_reader. This
    # composition control uses the pinned saved value without a third conversion.
    wave = Candidate("waveform", SOURCE_HASH, PATH, 34002, "settled-at-timestamp",
                     None, 32, BITS[34002], phase_verified=True, element_ids=("D",),
                     time_ticks=34002, time_unit_ps_proofs=(1,))
    monkeypatch.setattr("src.observation_provider.fst_observation_reader.read_observation",
                        lambda *args: ReaderResult(wave, None))
    result = observe(request, binding, capture_format="fst", capture=capture)
    assert result.reader_reason is None
    assert (result.selection.selected_source, result.selection.bits) == ("waveform", BITS[34002])

    readonly = replace(request, phase="ReadOnly")
    wave_only = observe(readonly, binding, capture_format="fst", capture=capture)
    assert wave_only.reader_reason is None
    assert (wave_only.selection.selected_source, wave_only.selection.bits) == ("unresolved", None)
    # Even an otherwise attributed settled waveform has no ReadOnly phase proof.
    assert [(r.source, r.reason) for r in select_observation(
        readonly, binding, (wave,)).rejected] == [("waveform", "phase_mismatch")]
    row = samples[0]
    live = Candidate("live", SOURCE_HASH, row["path"], row["time_ps"], row["phase"],
                     None, row["width"], row["bits"], phase_verified=True)
    selected = observe(readonly, binding, capture_format="fst", capture=capture,
                       live_candidate=live)
    assert selected.reader_reason is None
    assert (selected.selection.selected_source, selected.selection.bits,
            selected.selection.known_mask) == ("live", BITS[34002], "1" * 32)
    for mutation, reason in (({"source_digest": "0" * 64}, "source_mismatch"),
                             ({"observed_path": "processorci_top.core_addr"}, "path_mismatch"),
                             ({"time_ps": 52005}, "time_mismatch"),
                             ({"width": 31}, "width_mismatch"),
                             ({"phase": "settled-at-timestamp"}, "phase_mismatch"),
                             ({"phase_verified": False}, "phase_unverified")):
        bad = observe(readonly, binding, capture_format="fst", capture=capture,
                      live_candidate=replace(live, **mutation))
        assert bad.selection.selected_source == "unresolved"
        assert [(r.source, r.reason) for r in bad.selection.rejected] == [
            ("waveform", "phase_mismatch"), ("live", reason)]


@pytest.mark.parametrize("slot,field,value,reason", [
    (0, "source_sha256", "0" * 64, "source_mismatch"),
    (0, "wrapper_sha256", "0" * 64, "source_mismatch"),
    (1, "instance", "processorci_top.other", "identity_mismatch"),
    (1, "port", "core_addr", "identity_mismatch"),
    (1, "width", 31, "identity_mismatch"),
    (2, "run_sha256", "0" * 64, "capture_mismatch"),
    (2, "excerpt_sha256", "0" * 64, "capture_mismatch"),
    (2, "path", "processorci_top.core_addr", "identity_mismatch"),
    (2, "width", 31, "identity_mismatch"),
    (3, "trace_sha256", "0" * 64, "capture_mismatch"),
    (3, "path", "processorci_top.core_addr", "identity_mismatch"),
    (3, "element_ids", ("0",), "identity_mismatch"),
    (3, "width", 31, "identity_mismatch"),
    (4, "source_reviewed", False, "identity_unreviewed"),
    (4, "declaration_reviewed", False, "identity_unreviewed"),
])
def test_admission_mutations(slot, field, value, reason):
    _, _, *parts = evidence()
    if slot in (1, 2, 3):
        parts[slot] = (replace(parts[slot][0], **{field: value}),)
    else:
        parts[slot] = replace(parts[slot], **{field: value})
    result = admit(*parts)
    assert result.binding is None and result.reason == reason


def test_missing_review_duplicate_and_raw_attribution():
    _, _, pins, sources, lives, traces, review = evidence()
    assert admit(pins, sources, lives, traces, None).reason == "identity_unreviewed"
    assert admit(pins, sources, lives, traces + traces, review).reason == "ambiguous_evidence"
    core = CORE.read_bytes()
    wrapper = WRAPPER.read_bytes()
    excerpt = (FIXTURES / "m2_picorv32_clocked_reset_excerpt.json").read_bytes()
    vcd = (FIXTURES / "m2_picorv32_clocked_reset.vcd").read_bytes()
    live = (FIXTURES / "m2_picorv32_clocked_reset_live.jsonl").read_bytes()
    for before, after in ((b'"path": "processorci_top.Processor.mem_addr"',
                           b'"path": "processorci_top.core_addr"'),
                          (b'"phase": "ReadOnly"', b'"phase": "settled-at-timestamp"'),
                          (b'"range": "[31:0]"', b'"range": "[30:0]"')):
        with pytest.raises(AssertionError):
            inspect(core, wrapper, excerpt, vcd, live.replace(before, after, 1))
    for before, after in ((b'mem_addr [31:0]', b'mem_addr [30:0]'),
                          (b' D mem_addr [31:0]', b' X mem_addr [31:0]')):
        with pytest.raises(AssertionError):
            inspect(core, wrapper, excerpt, vcd.replace(before, after, 1), live)
    with pytest.raises(AssertionError):
        inspect(core, wrapper.replace(b'.mem_addr     (core_addr)',
                                       b'.mem_addr     (other_addr)'), excerpt, vcd, live)
