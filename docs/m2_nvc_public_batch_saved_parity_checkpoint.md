# M2-OBS pinned NVC public batch saved trace comparison

**Result:** the accepted public `read_batch` run's own 504-byte FST decoded through the bounded reader to the committed 877-byte VCD hash. The saved settled values and known masks equal all eight attributed live `ReadOnly` records. This is value agreement at the requested timestamps, with separate phase labels.

## Pinned evidence

The test verifies each committed raw fixture's byte count and SHA-256 before using it:

| Fixture under `tests/fixtures/` | Bytes | SHA-256 |
| --- | ---: | --- |
| `m2_nvc_public_batch_trace.fst` | 504 | `e2f551a18d17a0c28266c2963f78f2efd691fbbbc7c08b5831e8b172a7cd9340` |
| `m2_nvc_public_batch_trace.vcd` | 877 | `1f6bb2ff4b8d53f78790879aee886c5de2c60b53d67b90b3a376ca56bbf09e43` |
| `m2_nvc_public_batch_checkpoint.json` | 8,214 | `244936fda464161bff8b545c4ef6aaa265420be2acea386120e2048169e627fa` |
| `m2_nvc_public_batch_run.log` | 7,634 | `3432dbc6bdbff69ab3a9a5185f0b6632315951ed119b5386a8246ef36537adf4` |
| `m2_nvc_public_batch_cocotb.xml` | 831 | `0e2b75a7ec020a12cd0dbe72f0ac089f30d60166b6ae3f03e245923c4693a8d0` |

The checkpoint pins NVC `d3aa823ab66419f6a962c51a4a06f9e061f4800db104ff479ccd6d38e2567ea0`, `/usr/bin/fst2vcd` `727e1d46c9e0163a2e9fe393dfaab5b73f13915d98d433ffbfc3456ba678c622`, Cocotb 2.1.0, source `34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0`, wrapper `f6e9da8e0522937d504606e5273360d8b85b9ba11d5c7e6fee5608533fb15284`, config `8f5ac0230bcca793d2b7994a1f2220bc762e1006178cb930ded0c6864d2e154a`, Makefile `806bef6019b6891bffa05bed60d1d82bea8f57db1c2b34f892c3aa9540c25aff`, and generated case `3b1a04bb43df5342406fe86f9a240f7742118904d12984f94eb410d142679af5`. The test checks the saved command and frontend argv, raw log and XML hashes, two attributed live rows matching checkpoint `live` exactly, and one passing XML case. It also checks the accepted VHDL declarations and `u_core` instance through the provenance test helpers, then checks the **new** VCD's four exact, unique declarations. The older 498-byte run is used only as a historical provenance pin.

## Eight comparisons

Each VCD request uses the source-bound binding and selected IDs `&`, `'`, `(`, `)` respectively. The waveform candidate is `settled-at-timestamp` with 1 fs proof and raw ticks `5,000,000` or `15,000,000`. Each independent live candidate is `ReadOnly`. Both pass their own contract selection before bits and masks are compared.

| Time (ps) | Field | Waveform ID | Saved bits = live bits | Saved mask = live mask |
| ---: | --- | :---: | --- | --- |
| 5,000 | `internal_word` | `&` | `00000000` | `11111111` |
| 5,000 | `words[0]` | `'` | `00000000` | `11111111` |
| 5,000 | `words[1]` | `(` | `01010101` | `11111111` |
| 5,000 | `sentinel` | `)` | `UUUUUUUU` | `00000000` |
| 15,000 | `internal_word` | `&` | `10100011` | `11111111` |
| 15,000 | `words[0]` | `'` | `10100011` | `11111111` |
| 15,000 | `words[1]` | `(` | `01011100` | `11111111` |
| 15,000 | `sentinel` | `)` | `UUUUUUUU` | `00000000` |

A waveform-only `ReadOnly` selection is unresolved with `phase_mismatch` for all eight. Equal bits do not upgrade waveform phase.

## Negative controls and commands

The new suite rejects changed fixture pins, raw report pins, duplicate or mistimed log rows, altered selected VCD ID/path/index/width, and a same-time selected event. It rejects malformed live bits, wrong source/path/index/width/time/phase, and missing or extra fields. An altered valid live bit or unknown mask breaks the comparison. A changed FST fails with reader reason `fst_hash_mismatch` before conversion; selection with no candidate separately reports `no_candidate`. The parser's selected-event control reports `ambiguous_events`; ID/path/index/width controls report `identifier_mismatch`, `missing_path`, `index_mismatch`, and `width_mismatch` respectively.

Executed from the repository root:

```text
python -m pytest -q -x tests/test_m2_nvc_public_batch_saved_parity.py
# 30 passed; one bounded conversion of the committed FST
python -m pytest -q tests/test_observation_contract.py tests/test_m2_nvc_fst_reader.py tests/test_fst_observation_reader.py tests/test_observation_provider.py -k 'not pinned_reader_and_provider and not pinned_fst_selects_six_settled_values and not reader_uses_another_source_bound_vector_in_same_capture and not hashes_converter_and_limits and not pinned_values_and_exact_phase_fallback and not reader_failure_and_verified_live_are_separate and not bad_live_evidence_never_falls_back and not claimed_same_phase_conflict_is_unresolved'
# 75 passed, 16 deselected; no conversions
python -m pytest -q tests/test_m2_nvc_public_batch_saved_parity.py -k 'not one_bounded_same_run_fst_conversion'
# 39 passed, 1 deselected; no additional conversion
```

## Limits

This is a source-only check and did not rerun NVC or the 202-key collection. It does not establish waveform `ReadOnly` or delta-cycle parity, general generated-wrapper binding, alias identity, module consumer wiring, or a default capture format. `M2-OBS` remains Open with its 21 fixed gate IDs and the GNU body-only null policy.
