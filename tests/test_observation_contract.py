"""Small reviewed M2-OBS records; no simulator or disposable artifact needed.

Source/trace SHA-256 pins: SV c5ae5537ca8eebc339b1058ccc6719a87efe3c02a5c64b3d386e3b2fbd510baf,
FST 150f3c945a6b3bcaeecdba1bd842ec31956128e2f683cd07f9ce30981977e308;
VHDL 34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0,
GHW de5e1f1ab1fb901080288b4822ccc0eac97b43312861045d95dc531e19319427.
"""

from dataclasses import replace

import pytest

from src.observation_contract import Binding, Candidate, Request, select_observation


SV = "c5ae5537ca8eebc339b1058ccc6719a87efe3c02a5c64b3d386e3b2fbd510baf"
VHDL = "34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0"
FST = "150f3c945a6b3bcaeecdba1bd842ec31956128e2f683cd07f9ce30981977e308"
GHW = "de5e1f1ab1fb901080288b4822ccc0eac97b43312861045d95dc531e19319427"

# Reviewed live paths, waveform hierarchy/element IDs, and values from the two
# accepted live checkpoints. Both captures use a verified 1 ps physical unit.
ROWS = (
    (SV, FST, "internal_word", None, "processorci_top.u_core.internal_word", "processorci_top.u_core.internal_word", ("-",), "00000000", "10100011"),
    (SV, FST, "words", 0, "processorci_top.u_core.words[0]", "processorci_top.u_core.words.words[0]", (".",), "00000000", "10100011"),
    (SV, FST, "words", 1, "processorci_top.u_core.words[1]", "processorci_top.u_core.words.words[1]", ("/",), "01010101", "01011100"),
    (VHDL, GHW, "internal_word", None, "processorci_top.u_core.internal_word", "/processorci_top/u_core/internal_word", tuple(f"#{i}" for i in range(19, 27)), "00000000", "10100011"),
    (VHDL, GHW, "words", 0, "processorci_top.u_core.words[0]", "/processorci_top/u_core/words", tuple(f"#{i}" for i in range(27, 35)), "00000000", "10100011"),
    (VHDL, GHW, "words", 1, "processorci_top.u_core.words[1]", "/processorci_top/u_core/words", tuple(f"#{i}" for i in range(35, 43)), "01010101", "01011100"),
    (VHDL, GHW, "sentinel", None, "processorci_top.u_core.sentinel", "/processorci_top/u_core/sentinel", tuple(f"#{i}" for i in range(43, 51)), "UUUUUUUU", "UUUUUUUU"),
)


def case(row=ROWS[0], time_ps=5000):
    source, trace, field, index, live_path, wave_path, ids, first, second = row
    logical = f"u_core.{field}" + (f"[{index}]" if index is not None else "")
    bits = first if time_ps == 5000 else second
    request = Request(logical, source, time_ps, "settled-at-timestamp", index, 8)
    binding = Binding(logical, source, index, 8, live_path, wave_path, ids, True)
    wave = Candidate("waveform", source, wave_path, time_ps, "settled-at-timestamp", index, 8,
                     bits, phase_verified=True, element_ids=ids, time_unit_ps_proofs=(1,), time_ticks=time_ps)
    live = Candidate("live", source, live_path, time_ps, "ReadOnly", index, 8, bits,
                     phase_verified=True)
    assert len(trace) == 64  # The pinned trace digest accompanies this row.
    return request, binding, wave, live


@pytest.mark.parametrize("row", ROWS)
@pytest.mark.parametrize("time_ps", (5000, 15000))
def test_reviewed_settled_and_readonly(row, time_ps):
    request, binding, wave, live = case(row, time_ps)
    settled = select_observation(request, binding, (wave, live))
    assert (settled.selected_source, settled.bits, settled.observed_path) == ("waveform", wave.bits, wave.observed_path)
    assert settled.known_mask == ("00000000" if row[2] == "sentinel" else "11111111")
    assert ("live", "phase_mismatch") in [(r.source, r.reason) for r in settled.rejected]
    readonly = select_observation(replace(request, phase="ReadOnly"), binding, (wave, live))
    assert (readonly.selected_source, readonly.bits, readonly.observed_path) == ("live", live.bits, live.observed_path)
    assert ("waveform", "phase_mismatch") in [(r.source, r.reason) for r in readonly.rejected]


def test_same_timestamp_delta_cannot_use_settled_value():
    request, binding, wave, _ = case()
    result = select_observation(replace(request, phase="ReadOnly"), binding, (wave,))
    assert result.selected_source == "unresolved"
    assert result.rejected[0].reason == "phase_mismatch"
    assert select_observation(replace(request, phase="delta-1"), binding, (wave,)).rejected[0].reason == "unsupported_phase"


@pytest.mark.parametrize("change,expected", (
    ({"source_digest": VHDL}, "source_mismatch"),
    ({"observed_path": "processorci_top.data_out"}, "path_mismatch"),
    ({"index": 0}, "index_mismatch"),
    ({"time_ps": 15000}, "time_mismatch"),
    ({"width": 7}, "width_mismatch"),
    ({"element_ids": ("-", "-")}, "ambiguous_element_ids"),
    ({"time_unit_ps_proofs": ()}, "time_unit_absent"),
    ({"time_unit_ps_proofs": (1, 1000)}, "time_unit_conflict"),
    ({"bits": "0000000Q"}, "invalid_bits"),
))
def test_waveform_rejections(change, expected):
    request, binding, wave, _ = case()
    result = select_observation(request, binding, (replace(wave, **change),))
    assert result.selected_source == "unresolved"
    assert result.rejected[0].reason == expected


def test_equal_bits_do_not_establish_alias_or_binding():
    request, binding, wave, _ = case()
    alias = replace(wave, observed_path="processorci_top.data_out")
    result = select_observation(request, binding, (alias,))
    assert result.bits is None and result.rejected[0].reason == "path_mismatch"
    result = select_observation(request, replace(binding, source_verified=False), (wave,))
    assert result.selected_source == "unresolved" and result.rejected[0].reason == "unverified_binding"


def test_live_fallback_missing_handle_and_conflict():
    request, binding, wave, live = case()
    readonly = replace(request, phase="ReadOnly")
    missing = select_observation(readonly, binding, (wave, replace(live, visible=False, bits=None)))
    assert missing.selected_source == "unresolved"
    assert {r.reason for r in missing.rejected} == {"phase_mismatch", "missing_handle"}
    fallback = select_observation(request, binding, (replace(wave, time_unit_ps_proofs=()), replace(live, phase=request.phase)))
    assert fallback.selected_source == "live" and fallback.rejected[0].reason == "time_unit_absent"
    conflict = select_observation(request, binding, (wave, replace(live, phase=request.phase, bits="11111111")))
    assert conflict.selected_source == "unresolved"
    assert [r.reason for r in conflict.rejected] == ["value_conflict", "value_conflict"]


def test_unknown_alphabet_preserved():
    request, binding, wave, _ = case()
    result = select_observation(request, binding, (replace(wave, bits="01UXZWLH"),))
    assert (result.bits, result.known_mask) == ("01UXZWLH", "11000000")


def test_phase_proof_and_malformed_bit_width():
    request, binding, wave, live = case()
    unproved = select_observation(request, binding, (replace(wave, phase_verified=False),))
    assert unproved.selected_source == "unresolved" and unproved.rejected[0].reason == "phase_unverified"
    malformed = select_observation(request, binding, (replace(wave, bits="0000000"),))
    assert malformed.selected_source == "unresolved" and malformed.rejected[0].reason == "width_mismatch"
    no_live_proof = select_observation(replace(request, phase="ReadOnly"), binding,
                                       (replace(live, phase_verified=False),))
    assert no_live_proof.rejected[0].reason == "phase_unverified"


def test_no_candidate_is_explicitly_unresolved():
    request, binding, _, _ = case()
    result = select_observation(replace(request, phase="ReadOnly"), binding, ())
    assert result.selected_source == "unresolved" and result.rejected[0].reason == "no_candidate"


def test_runtime_provenance_and_source_kind_fail_closed():
    request, binding, wave, _ = case()
    cases = (
        (replace(request, source_digest=""), binding, wave, "invalid_source_digest"),
        (request, replace(binding, live_path=""), wave, "unverified_binding"),
        (request, binding, replace(wave, source="unknown"), "unsupported_source"),
    )
    for req, bound, candidate, reason in cases:
        result = select_observation(req, bound, (candidate,))
        assert result.selected_source == "unresolved"
        assert result.rejected[0].reason == reason
