"""Pure public admission of the pinned real Ibex source/live/FST identity."""

from dataclasses import replace
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import runpy
import xml.etree.ElementTree as ET

import pytest

from src.observation_binding_admission import (
    LivePath, Pins, ReviewedIdentity, TraceDeclaration, admit_binding,
)
from src.observation_sv_source_binding import PROFILES, extract_source_selection


ROOT = Path(__file__).resolve().parents[1]
EXCERPT = ROOT / "tests/fixtures/m2_ibex_binding_excerpt.json"
EXCERPT_SHA = "8838f2e1aa80b312248856f78ff598fd9c77b433e1f2995eabddbafe707eb501"
SCRATCH = Path("/tmp/m2-ibex-live-fst-49977827")
PATH = "processorci_top.Processor.instr_addr_o"
LOGICAL = "Processor.instr_addr_o"
BITS = "00000000000000000000000010000000"
TIMES = (5000, 15000)
RAW_NAMES = ("live.jsonl", "dump.fst", "dump.vcd", "cocotb.xml")


class UnsupportedEvidence(Exception):
    """A saved raw artifact required for review is unavailable."""


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def saved_raw(root=SCRATCH):
    raw = {}
    for name in RAW_NAMES:
        try:
            raw[name] = (root / name).read_bytes()
        except FileNotFoundError as exc:
            raise UnsupportedEvidence(f"missing saved raw artifact: {name}") from exc
    return raw


def parse_vcd(raw):
    """Read every declaration and selected event from the complete saved VCD."""
    scope, declarations, events = [], [], []
    scale, tick, header = None, 0, True
    for line in raw.decode("ascii").splitlines():
        fields = line.split()
        if not fields:
            continue
        if header:
            if fields[0] == "$timescale":
                assert scale is None
                # This captured VCD uses a separate content line.
                continue
            if scale is None and re.fullmatch(r"1ps", fields[0]):
                scale = 1
            elif fields[0] == "$scope":
                assert len(fields) == 4 and fields[-1] == "$end"
                scope.append(fields[2])
            elif fields[0] == "$upscope":
                assert scope
                scope.pop()
            elif fields[0] == "$var":
                assert len(fields) in (6, 7) and fields[-1] == "$end"
                declarations.append((".".join((*scope, fields[4])), int(fields[2]),
                                     fields[3], fields[5] if len(fields) == 7 else ""))
            elif fields[0] == "$enddefinitions":
                assert fields == ["$enddefinitions", "$end"] and not scope
                header = False
        elif fields[0].startswith("#"):
            tick = int(fields[0][1:])
        elif fields[0].startswith("b") and len(fields) == 2 and fields[1] == "J#":
            bits = fields[0][1:].lower().zfill(32)
            assert re.fullmatch(r"[01xz]{32}", bits)
            events.append((tick, fields[1], bits))
    assert not header and scale == 1 and tick >= max(TIMES)
    return declarations, events


def review_raw(excerpt, raw):
    """Fail before constructing admission records if independent evidence drifts."""
    assert excerpt["scratch_root"] == str(SCRATCH)
    assert excerpt["source_hashes"]["core_top"] == PROFILES["ibex"].core_sha256
    assert excerpt["source_hashes"]["wrapper"] == PROFILES["ibex"].wrapper_sha256
    assert excerpt["source_hashes"]["published_config"] == PROFILES["ibex"].config_sha256
    assert excerpt["binding"]["trace_sha256"] == excerpt["artifact_hashes"]["dump.fst"]["sha256"]
    for name in RAW_NAMES:
        assert (sha(raw[name]), len(raw[name])) == (
            excerpt["artifact_hashes"][name]["sha256"],
            excerpt["artifact_hashes"][name]["size"],
        )
    suite = ET.fromstring(raw["cocotb.xml"])
    cases = suite.findall(".//testcase")
    assert len(cases) == 1 and cases[0].get("name") == "capture_ibex_binding"
    assert suite.find(".//testsuite").attrib.items() >= {"errors": "0", "failures": "0", "tests": "1"}.items()

    declarations, events = parse_vcd(raw["dump.vcd"])
    assert len(declarations) == excerpt["vcd_declaration_count"] == 3302
    assert [d for d in declarations if d[0] == PATH] == [(PATH, 32, "J#", "[31:0]")]
    assert sum(d[2] == "J#" for d in declarations) == 1
    assert excerpt["selected_declaration"] == {"path": PATH, "width": 32,
                                                "id": "J#", "range": "[31:0]"}
    assert events == [(0, "J#", BITS)]
    assert excerpt["selected_events"] == [{"time_ps": 0, "id": "J#",
                                            "bits": BITS, "known_mask": "ffffffff"}]
    assert excerpt["waveform_checkpoints"] == [
        {"time_ps": time, "phase": "settled-at-timestamp", "last_event_time_ps": 0,
         "bits": BITS, "known_mask": "ffffffff"} for time in TIMES]
    for time in TIMES:
        assert [e for e in events if e[0] <= time][-1] == (0, "J#", BITS)

    rows = [json.loads(line) for line in raw["live.jsonl"].splitlines()]
    assert len(rows) == 2 and rows == excerpt["binding"]["live"]
    assert [r["time_ps"] for r in rows] == list(TIMES)
    for row in rows:
        assert row == {"time_ps": row["time_ps"], "phase": "ReadOnly",
                       "top_path": "processorci_top", "instance_path": "processorci_top.Processor",
                       "path": PATH, "width": 32, "range": "[31:0]", "bits": BITS,
                       "known_mask": "ffffffff", "core_addr_path": "processorci_top.core_addr",
                       "core_addr_width": 32, "core_addr_bits": BITS,
                       "core_addr_known_mask": "ffffffff"}


def evidence():
    try:
        raw = saved_raw()
    except UnsupportedEvidence as exc:
        pytest.skip(str(exc))
    excerpt_bytes = EXCERPT.read_bytes()
    assert sha(excerpt_bytes) == EXCERPT_SHA
    excerpt = json.loads(excerpt_bytes)
    review_raw(excerpt, raw)
    # Reuse the exact recorded -E bytes and PreprocessRecord, without running tools.
    source_inputs = runpy.run_path(str(ROOT / "tests/test_m2_real_sv_source_association.py"))["inputs"]("ibex")
    core, wrapper, config, selected, record = source_inputs
    profile = PROFILES["ibex"]
    outcome = extract_source_selection("ibex", *source_inputs,
                                       core_pin=profile.core_sha256,
                                       wrapper_pin=profile.wrapper_sha256,
                                       config_pin=profile.config_sha256)
    assert outcome.reason is None and outcome.selection is not None
    assert b".instr_addr_o" in selected and b"(core_addr)" in selected
    assert excerpt["source_hashes"]["core_top"] == sha(core)
    assert excerpt["source_hashes"]["wrapper"] == sha(wrapper)
    assert excerpt["source_hashes"]["published_config"] == sha(config)
    pins = Pins(profile.core_sha256, profile.wrapper_sha256,
                sha(raw["live.jsonl"]), sha(raw["dump.fst"]), EXCERPT_SHA, "fst")
    source = outcome.selection
    live = LivePath(LOGICAL, pins.source_sha256, pins.wrapper_sha256,
                    pins.run_sha256, pins.excerpt_sha256, PATH, None, 32)
    trace = TraceDeclaration(LOGICAL, pins.source_sha256, pins.wrapper_sha256,
                             pins.run_sha256, pins.trace_sha256, pins.excerpt_sha256,
                             "fst", PATH, ("J#",), None, 32)
    review = ReviewedIdentity(True, True, LOGICAL, "processorci_top.Processor",
                              "instr_addr_o", None, 32, PATH, PATH, ("J#",))
    return raw, excerpt, source_inputs, pins, (source,), (live,), (trace,), review


def admit(parts):
    return admit_binding(LOGICAL, None, 32, *parts)


def test_public_ibex_admission():
    _, _, _, *parts = evidence()
    pins, sources, lives, traces, review = parts
    unresolved = admit_binding(LOGICAL, None, 32, pins, sources, (), (), None)
    assert unresolved.binding is None and unresolved.reason == "missing_evidence"
    result = admit(parts)
    assert result.reason is None
    binding = result.binding
    assert binding is not None and binding.source_verified is True
    assert (binding.logical_path, binding.source_digest, binding.index, binding.width,
            binding.live_path, binding.waveform_path, binding.waveform_element_ids) == (
                LOGICAL, pins.source_sha256, None, 32, PATH, PATH, ("J#",))


@pytest.mark.parametrize("slot,field,value,reason", [
    (0, "source_sha256", "0" * 64, "source_mismatch"),
    (0, "wrapper_sha256", "0" * 64, "source_mismatch"),
    (1, "instance", "processorci_top.Other", "identity_mismatch"),
    (1, "port", "core_addr", "identity_mismatch"),
    (2, "path", "processorci_top.core_addr", "identity_mismatch"),
    (2, "width", 31, "identity_mismatch"),
    (2, "index", 0, "identity_mismatch"),
    (2, "phase", "Normal", "identity_mismatch"),
    (3, "path", "processorci_top.core_addr", "identity_mismatch"),
    (3, "element_ids", ("wrong",), "identity_mismatch"),
    (3, "element_ids", ("J#", "J#"), "invalid_declaration"),
    (3, "index", 0, "identity_mismatch"),
    (3, "width", 31, "identity_mismatch"),
    (3, "phase", "ReadOnly", "identity_mismatch"),
    (2, "run_sha256", "0" * 64, "capture_mismatch"),
    (2, "excerpt_sha256", "0" * 64, "capture_mismatch"),
    (3, "trace_sha256", "0" * 64, "capture_mismatch"),
    (3, "capture_format", "ghw", "capture_mismatch"),
    (4, "source_reviewed", False, "identity_unreviewed"),
    (4, "declaration_reviewed", False, "identity_unreviewed"),
])
def test_admission_controls(slot, field, value, reason):
    _, _, _, *parts = evidence()
    if slot in (1, 2, 3):
        parts[slot] = (replace(parts[slot][0], **{field: value}),)
    else:
        parts[slot] = replace(parts[slot], **{field: value})
    result = admit(parts)
    assert result.binding is None and result.reason == reason


def test_raw_and_source_controls(tmp_path):
    raw, excerpt, source_inputs, pins, sources, lives, traces, review = evidence()
    with pytest.raises(UnsupportedEvidence, match="missing saved raw artifact"):
        saved_raw(tmp_path)
    assert admit((pins, sources, lives, traces, None)).reason == "identity_unreviewed"
    assert admit((pins, sources, lives, traces + traces, review)).reason == "ambiguous_evidence"
    for name, before, after in (
        ("live.jsonl", b'"phase": "ReadOnly"', b'"phase": "Normal"'),
        ("live.jsonl", b'"time_ps": 5000', b'"time_ps": 5001'),
        ("live.jsonl", PATH.encode(), b"processorci_top.core_addr"),
        ("live.jsonl", b'"range": "[31:0]"', b'"range": "[30:0]"'),
        ("dump.vcd", b'J# instr_addr_o [31:0]', b'X# instr_addr_o [31:0]'),
        ("dump.vcd", b'J# instr_addr_o [31:0]', b'J# instr_addr_o [30:0]'),
        ("dump.vcd", b'b00000000000000000000000010000000 J#',
         b'b00000000000000000000000000000000 J#'),
    ):
        assert before in raw[name]
        changed = dict(raw, **{name: raw[name].replace(before, after, 1)})
        repinned = deepcopy(excerpt)
        repinned["artifact_hashes"][name] = {"sha256": sha(changed[name]),
                                              "size": len(changed[name])}
        with pytest.raises(AssertionError):
            review_raw(repinned, changed)
    duplicate = raw["dump.vcd"].replace(
        b"$enddefinitions $end", b"$var wire 32 J# duplicate [31:0] $end\n$enddefinitions $end", 1)
    assert sum(d[2] == "J#" for d in parse_vcd(duplicate)[0]) == 2
    repinned = deepcopy(excerpt)
    repinned["artifact_hashes"]["dump.vcd"] = {"sha256": sha(duplicate),
                                                   "size": len(duplicate)}
    with pytest.raises(AssertionError):
        review_raw(repinned, dict(raw, **{"dump.vcd": duplicate}))
    core, wrapper, config, selected, record = source_inputs
    profile = PROFILES["ibex"]
    def extract(parts, **changes):
        return extract_source_selection("ibex", *parts,
            core_pin=changes.get("core_pin", profile.core_sha256),
            wrapper_pin=changes.get("wrapper_pin", profile.wrapper_sha256),
            config_pin=changes.get("config_pin", profile.config_sha256))
    assert extract((core + b" ", wrapper, config, selected, record)).selection is None
    assert extract((core, wrapper + b" ", config, selected, record)).selection is None
    assert extract((core, wrapper, config + b" ", selected, record)).selection is None
    assert extract((core, wrapper, config, selected + b" ", record)).selection is None
    for pin in ("core_pin", "wrapper_pin", "config_pin"):
        assert extract(source_inputs, **{pin: "0" * 64}).selection is None
    assert extract((core, wrapper, config, selected,
                    replace(record, output_sha256="0" * 64))).selection is None
    assert extract((core, wrapper, config, selected,
                    replace(record, argv=record.argv + ("-DOTHER",)))).selection is None
