# M2-OBS GHDL live internal visibility check

**Status:** prepared for coordinator dispatch against the existing frozen `M2-OBS` row. This is one evidence checkpoint, not a new gate, reader choice, or M3 entry. Inspector base is clean `d33fbd9` or a clean descendant. The 21-gate denominator and accepted GNU-null policy stay fixed.

## Concrete question

The same-fixture FST/GHW checkpoint `70b554b` matched 14 source-defined **settled waveform values** and retained an unknown GHW sentinel. Its Cocotb test asserted only wrapper ports; its log printed internal expected values as constants. It therefore did not show whether GHDL 6.0.0/Cocotb 2.1.0 can read `u_core.internal_word`, `u_core.words(0..1)`, or `u_core.sentinel` through its live VPI/GPI hierarchy at `ReadOnly`. This matters to the original master §4 fallback rule: a waveform-visible signal cannot be assigned a usable live fallback by assumption. The earlier `tests/test_ghw_identity_phase.py` likewise reads a flattened wrapper `core_words` port, not these internal array handles. The question is whether the **same pinned VHDL fixture** exposes each internal value live, and whether any visible live value agrees with its same-run GHW settled value at the two checked times.

## File ownership and exact pins

- Own only new `tests/test_m2_ghdl_live_visibility.py` and `docs/m2_ghdl_live_visibility_checkpoint.md`. Do not edit production `src/`, existing M2 tests/docs, the ledger/checklist, source checkouts, or the neutral contract. Use an opt-in focused test and a disposable scratch directory.
- Reuse the exact `VHDL_CORE` and `VHDL_WRAPPER` constants from `tests/test_m2_cross_format_parity.py` without changing their bytes: SHA-256 `34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0` and `f6e9da8e0522937d504606e5273360d8b85b9ba11d5c7e6fee5608533fb15284`. The prior config SHA-256 is `8f5ac0230bcca793d2b7994a1f2220bc762e1006178cb930ded0c6864d2e154a`; preserve its ordered source/top/flags. A new Cocotb module may differ, and its hash must be recorded. Report installed `/usr/bin/ghdl` 6.0.0, `/usr/bin/ghwdump`, and an isolated Cocotb **2.1.0** executable/version. The system Cocotb is 2.0.1; do not silently use it.

## Phase and value oracle

Use the same 5 ns reset rising edge and 15 ns free rising edge (`data_in=0xA3`) as `tests/test_m2_cross_format_parity.py`. At each `ReadOnly` checkpoint, independently assert the visible top ports and log actual (not constant expected) values and handle paths for `u_core.internal_word`, both `u_core.words` indices, and `u_core.sentinel`. Expected known values: at 5 ns `internal_word=00`, `words(0)=00`, `words(1)=55`; at 15 ns `A3`, `A3`, `5C`. The VHDL sentinel is unassigned and expected as `UUUUUUUU`. Record exact `get_sim_time(unit='ps')` and the ReadOnly phase in the live log.

For each requested internal handle, classify **visible with exact bits**, **missing/unexposed**, **ambiguous index or width**, or **read error**. An absent handle is an observed visibility limit, not a zero or a failed value assertion. If a handle is visible but differs from the oracle, fail the focused test and save the mismatch. Do not create an alternate flattened port or change VHDL to make an inaccessible internal array pass. Use the same-run `ghwdump -H -t` hierarchy and `-H -T -s` values with the captured effective `ghdl -r --time-resolution=ps` as the only physical-time authority. Compare live and GHW at 5,000/15,000 ps only for handles with verified source/index/width identity. Record GHW values even when Cocotb live visibility is missing. A GHW `U` is unknown, not zero; reject missing or conflicting unit metadata in a pure negative check.

This is a **ReadOnly live versus settled-at-timestamp waveform** check. The installed GHW reader omitted a previously demonstrated same-timestamp delta transient; neither this test nor equal checkpoint bits proves full phase equivalence. A source-level wrapper port map may explain aliases, but equal values do not prove alias identity.

## Budget and disposition

- At most **one small GHDL/GHW build and one Cocotb run**, with a 90-second wall cap, then read-only hierarchy/value extraction on that trace. No Verilator rerun, no real processor, no broad pytest, no CSV, and no production parser. This needs **one exclusive simulator slot** until the bounded run finishes. If the pinned Cocotb environment cannot be established, stop before the build and report that dependency.
- Commit the focused test and checkpoint with exact command, argv, hashes, XML, trace size, per-handle live visibility, source/index mapping, known masks, metadata-negative outcome, and explicit limits. A passing result may be either verified live/settled agreement for visible handles or a documented GHDL live-visibility gap with passing top-port control. Keep `M2-OBS` Open; report the specific fallback implication for later reader work without choosing a default format.
