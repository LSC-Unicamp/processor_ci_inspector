"""Bounded, in-memory admission controls over committed attribution."""

import ast
from dataclasses import replace
import hashlib
import json
from pathlib import Path

import pytest

from src.observation_binding_admission import (
    Pins, SourceSelection, LivePath, TraceDeclaration, ReviewedIdentity,
    admit_binding,
)


ROOT = Path(__file__).resolve().parents[1]
SOURCE = "c5ae5537ca8eebc339b1058ccc6719a87efe3c02a5c64b3d386e3b2fbd510baf"
WRAPPER = "942c262e5d7090213f904edc7d6336669886969f3c1b62fb8cd7490a76cdc827"
RUN = "1da5fda05b2fac7d5ba8a82d7ec6dafcb531a3af84a18f80effcb3901d113fbf"
TRACE = "150f3c945a6b3bcaeecdba1bd842ec31956128e2f683cd07f9ce30981977e308"
EXCERPT = "517817a7f5b1390f0b49838309bb50a00139e4ca419b33e6fcb65e77dbb24998"
LOGICAL = "u_core.words[0]"
LIVE = "processorci_top.u_core.words[0]"
WAVE = "processorci_top.u_core.words.words[0]"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def _literal(name):
    tree = ast.parse((ROOT / "tests/test_m2_cross_format_parity.py").read_text())
    values = [ast.literal_eval(node.value).encode() for node in tree.body
              if isinstance(node, ast.Assign) and len(node.targets) == 1
              and isinstance(node.targets[0], ast.Name) and node.targets[0].id == name]
    assert len(values) == 1
    return values[0]


def parity_evidence():
    core, wrapper = _literal("SV_CORE"), _literal("SV_WRAPPER")
    assert digest(core) == SOURCE and digest(wrapper) == WRAPPER
    assert core.count(b"logic [7:0] words [0:1];") == 1
    assert wrapper.count(b"parity_core u_core (.clk(sys_clk), .rst(sys_rst),") == 1
    raw = (ROOT / "tests/fixtures/m2_binding_live_excerpt.json").read_bytes()
    assert digest(raw) == EXCERPT
    run = json.loads(raw)["runs"]["verilator"]
    assert (run["source_sha256"], run["wrapper_sha256"], run["report_sha256"],
            run["trace"]["sha256"]) == (SOURCE, WRAPPER, RUN, TRACE)
    assert digest((ROOT / "tests/fixtures/m2_parity_verilator.fst").read_bytes()) == TRACE
    for record in run["live"]:
        assert record["core_path"] == "processorci_top.u_core"
        assert record["fields"]["words[0]"] == {
            "path": LIVE, "index": 0, "indices": [0, 1],
            "declared_width": 8, "bit_count": 8, "status": "visible with exact bits"}
    pins = Pins(SOURCE, WRAPPER, RUN, TRACE, EXCERPT, "fst")
    source = SourceSelection(LOGICAL, SOURCE, WRAPPER, "processorci_top.u_core", "words", 0, 8)
    live = LivePath(LOGICAL, SOURCE, WRAPPER, RUN, EXCERPT, LIVE, 0, 8)
    trace = TraceDeclaration(LOGICAL, SOURCE, WRAPPER, RUN, TRACE, EXCERPT,
                             "fst", WAVE, (".",), 0, 8)
    # The reviewed FST array scope and selected ID are attributed in the
    # committed provenance checkpoint; this is a caller review statement.
    review = ReviewedIdentity(True, True, LOGICAL, source.instance, source.port,
                              0, 8, LIVE, WAVE, (".",))
    return pins, (source,), (live,), (trace,), review


def call(pins, sources, lives, traces, review):
    return admit_binding(LOGICAL, 0, 8, pins, sources, lives, traces, review)


def test_pinned_parity_binding():
    result = call(*parity_evidence())
    assert result.reason is None
    assert result.binding is not None and result.binding.source_verified
    assert result.binding.live_path == LIVE
    assert result.binding.waveform_path == WAVE
    assert result.binding.waveform_element_ids == (".",)


@pytest.mark.parametrize("slot,field,value,reason", [
    (0, "source_sha256", "0" * 64, "source_mismatch"),
    (0, "wrapper_sha256", "0" * 64, "source_mismatch"),
    (1, "instance", "processorci_top.other", "identity_mismatch"),
    (1, "port", "other", "identity_mismatch"),
    (1, "index", 1, "identity_mismatch"),
    (2, "run_sha256", "0" * 64, "capture_mismatch"),
    (2, "path", "processorci_top.u_core.words[1]", "identity_mismatch"),
    (2, "width", 9, "identity_mismatch"),
    (3, "trace_sha256", "0" * 64, "capture_mismatch"),
    (3, "capture_format", "ghw", "capture_mismatch"),
    (3, "path", "processorci_top.u_core.words.words[1]", "identity_mismatch"),
    (3, "element_ids", ("/",), "identity_mismatch"),
    (3, "element_ids", (".", "."), "invalid_declaration"),
    (3, "index", 1, "identity_mismatch"),
    (4, "source_reviewed", False, "identity_unreviewed"),
    (4, "declaration_reviewed", False, "identity_unreviewed"),
])
def test_mutations_fail_closed(slot, field, value, reason):
    evidence = list(parity_evidence())
    if slot in (1, 2, 3):
        evidence[slot] = (replace(evidence[slot][0], **{field: value}),)
    else:
        evidence[slot] = replace(evidence[slot], **{field: value})
    result = call(*evidence)
    assert result.binding is None and result.reason == reason


def test_missing_duplicate_and_same_value_decoy():
    pins, sources, lives, traces, review = parity_evidence()
    assert call(pins, (), lives, traces, review).reason == "missing_evidence"
    assert call(pins, sources, lives + lives, traces, review).reason == "ambiguous_evidence"
    assert call(pins, sources, lives, traces + traces, review).reason == "ambiguous_evidence"
    # No values enter the admission API. A decoy with another identity cannot
    # establish or disturb this exact mapping.
    decoy = replace(lives[0], logical_path="u_core.words[1]", path="processorci_top.u_core.words[1]")
    assert call(pins, sources, lives + (decoy,), traces, review).reason is None
    assert call(pins, sources, (decoy,), traces, review).reason == "missing_evidence"


def test_ibex_excerpt_without_committed_source_review_remains_unresolved():
    raw = (ROOT / "tests/fixtures/m2_ibex_binding_excerpt.json").read_bytes()
    assert digest(raw) == "8838f2e1aa80b312248856f78ff598fd9c77b433e1f2995eabddbafe707eb501"
    data = json.loads(raw)
    assert data["selected_declaration"] == {
        "path": "processorci_top.Processor.instr_addr_o", "width": 32,
        "id": "J#", "range": "[31:0]"}
    hashes = data["source_hashes"]
    pins = Pins(hashes["core_top"], hashes["wrapper"],
                data["artifact_hashes"]["live.jsonl"]["sha256"],
                data["artifact_hashes"]["dump.fst"]["sha256"], digest(raw), "fst")
    path = data["selected_declaration"]["path"]
    source = SourceSelection("Processor.instr_addr_o", pins.source_sha256,
                             pins.wrapper_sha256, "processorci_top.Processor", "instr_addr_o", None, 32)
    live = LivePath(source.logical_path, pins.source_sha256, pins.wrapper_sha256,
                    pins.run_sha256, pins.excerpt_sha256, path, None, 32)
    trace = TraceDeclaration(source.logical_path, pins.source_sha256, pins.wrapper_sha256,
                             pins.run_sha256, pins.trace_sha256, pins.excerpt_sha256,
                             "fst", path, ("J#",), None, 32)
    result = admit_binding(source.logical_path, None, 32, pins, (source,), (live,),
                           (trace,), None)
    assert result.binding is None and result.reason == "identity_unreviewed"
