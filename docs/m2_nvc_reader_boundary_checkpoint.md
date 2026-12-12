# M2-OBS saved NVC FST reader boundary

This source-only check uses the committed 492-byte `tests/fixtures/m2_parity_nvc.fst` from accepted NVC checkpoint `c32387e`. It neither reruns NVC nor changes the original saved report. That report's `peak_bytes` field repeats the **final** 492-byte size; peak size was not measured, as recorded in `docs/m2_nvc_fst_feasibility_checkpoint.md`.

## Byte pins and bounded read

| Bytes | Size | SHA-256 |
| --- | ---: | --- |
| Committed FST | 492 | `ceaf59ecd89a0a14f1cbab0f65412aa2b9bd38652afdde77c2d3fe3ed064cdc3` |
| `/usr/bin/fst2vcd` | pinned executable | `727e1d46c9e0163a2e9fe393dfaab5b73f13915d98d433ffbfc3456ba678c622` |
| Converted VCD | 877 | `91b0ebb2eaaa9cd3ecb3c7ab3fbbdf546fcd039b19baa5437015efe07aabacfe` |
| `VHDL_CORE` in `tests/test_m2_cross_format_parity.py` | source bytes | `34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0` |
| `VHDL_WRAPPER` in the same file | source bytes | `f6e9da8e0522937d504606e5273360d8b85b9ba11d5c7e6fee5608533fb15284` |

The test rehashes all five available byte sets. Its first conversion runs only the pinned `/usr/bin/fst2vcd` with a five-second timeout and 16 KiB output file cap, then checks the exact converted size and hash before inspecting text. The current reader's own bounded conversion is the second and last conversion of the committed FST. No simulator was used.

## Exact converted trace inventory

The VCD has one `1fs` timescale and two `vhdl_architecture` scopes, `processorci_top` and its child `u_core`. All eight-bit vector bounds occur inside each reference name; no `$var` has a separate bounds token. At 5,000 ps the VCD tick is 5,000,000; at 15,000 ps it is 15,000,000. Events also occur at ticks 0 and 10,000,000. The table shows the latest value at each requested tick, taken from the converted bytes.

| Full path | ID | Width | 5,000 ps | 15,000 ps |
| --- | --- | ---: | --- | --- |
| `processorci_top.sys_clk` | `!` | 1 | `1` | `1` |
| `processorci_top.sys_rst` | `"` | 1 | `1` | `0` |
| `processorci_top.data_in[7:0]` | `#` | 8 | `00000000` | `10100011` |
| `processorci_top.data_out[7:0]` | `$` | 8 | `00000000` | `10100011` |
| `processorci_top.u_core.clk` | `!` | 1 | `1` | `1` |
| `processorci_top.u_core.rst` | `"` | 1 | `1` | `0` |
| `processorci_top.u_core.data_in[7:0]` | `#` | 8 | `00000000` | `10100011` |
| `processorci_top.u_core.data_out[7:0]` | `%` | 8 | `00000000` | `10100011` |
| `processorci_top.u_core.internal_word[7:0]` | `&` | 8 | `00000000` | `10100011` |
| `processorci_top.u_core.words[0][7:0]` | `'` | 8 | `00000000` | `10100011` |
| `processorci_top.u_core.words[1][7:0]` | `(` | 8 | `01010101` | `01011100` |
| `processorci_top.u_core.sentinel[7:0]` | `)` | 8 | `UUUUUUUU` | `UUUUUUUU` |

IDs `!`, `"`, and `#` are each shared by a top input and its connected `u_core` input. This is a declaration fact, not proof of an alias or source binding. The two indexed `words` elements have distinct paths **and** distinct IDs (`'` and `(`); their equal values at 5,000 ps would be insufficient to establish identity. The sentinel's eight `U` bits start at tick zero and remain the latest value at both checkpoints. The other listed eight-bit selected values are known bits.

## Current reader result and independent boundaries

An explicit **fixture-only** request/binding for `u_core.internal_word`, width 8, 5,000 ps, `settled-at-timestamp`, path `processorci_top.u_core.internal_word[7:0]`, and ID `&` reaches `read_observation`. It returns `candidate=None, reason="malformed_vcd"`. The supplied `Binding.source_verified=True` satisfies an API guard only; this check does **not** establish the source-to-live or source-to-waveform mapping independently. The exact FST, converter, VCD, and core hashes establish byte provenance, not that binding.

Detection order in `src/fst_observation_reader.py` explains why the reported reason masks later differences:

1. `_validate_binding` runs first. With an indexed NVC path ending in `[0][7:0]`, its required terminal `[0]` convention returns `index_mismatch` before parsing. The unindexed `internal_word` request passes this precheck.
2. The declaration parser rejects the first `vhdl_architecture` scope as `malformed_vcd`; it only accepts `module` and `sv_array`. This is the actual unindexed reader result.
3. If scope kind alone were accepted, the second declaration using ID `!` would fail the global unique-ID check as `duplicate_identifier`. IDs `"` and `#` repeat too. Those are connected-input declarations elsewhere in the trace, even when `internal_word` is selected. The two `words` IDs themselves are distinct.
4. If shared IDs were supported with an unambiguous declaration map, the single `1fs` timescale would fail the reader's exact `1ps` check as `conflicting_timescale`. The observation contract records time in integer picoseconds and requires one positive **integer** `time_unit_ps_proofs` member with `time_ticks * unit == request.time_ps`. A 1 fs tick is 0.001 ps, so the existing proof shape cannot express its physical unit. The sampled ticks happen to be divisible by 1,000, but silently calling each raw tick one ps would be false.
5. If the timescale were represented exactly, the selected NVC path has `[7:0]` in its name and no separate range token. The current exact-path lookup would return `missing_path` for the old unsuffixed convention; binding to the actual NVC path reaches `width_mismatch` because the reader requires a separate `[7:0]` token. The indexed-path suffix check remains an additional preparse obstacle for `words[0]` and `words[1]`.
6. During event parsing, the reader accepts only `[01]+` vector bits. The `UUUUUUUU` sentinel is an **unselected** ID when reading `internal_word`, yet its tick-zero event would produce `invalid_bits` under the current global validation. Selecting the sentinel would also need eight-state bits preserved through the candidate and known-mask contract, which already recognizes `U` and would give an all-zero known mask if a trustworthy candidate existed. This reader cannot emit that candidate.

The `1fs` scale, scope kind, range placement, shared IDs, and unknown event are format or representation barriers for this saved capture; the actual names and values, 12-declaration inventory, four event timestamps, and three particular shared pairs are fixture-specific facts used for exact controls. The `words` path convention matters when those indexed internal paths are selected. The shared IDs and unselected sentinel matter even for `internal_word` because the present parser validates every declaration and vector event globally. None of the converted waveform's timestamps proves a `ReadOnly` or delta phase.

## Negative controls and decision

A test-only inventory over a copy of the converted VCD rejects a changed selected path or ID, a duplicate selected declaration, collapsed `words` IDs, a changed sample time, changed selected `words[1]` and `internal_word` values to zero, and a changed `U` sentinel to zero. These are pure byte controls; they do not claim the production parser accepted an altered NVC VCD. Separate backend controls reject wrong source/FST/converter hashes before conversion and a wrong VCD hash before parsing. Focused run: `python -m pytest -q tests/test_m2_nvc_reader_boundary.py` passed 11 tests.

**Smallest safe decision now: explicitly unsupported NVC FST reader boundary.** A later finite extension would need exact 1 fs to integer-ps conversion proof for requested ticks, a declaration model that permits verified shared IDs without inferring aliases from values, VHDL scope/range/index handling for selected paths, preservation of `U` and known masks, and independent fixture source-binding evidence. This checkpoint adds no production normalizer, `ReadOnly` inference, module consumer, default-format choice, or gate closure. `M2-OBS` remains Open with its 21 IDs and accepted GNU body-only null policy unchanged.
