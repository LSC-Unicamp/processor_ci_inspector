# M2-OBS pinned NVC fixture binding provenance checkpoint

The source-only check justifies four fixture-specific bindings—`internal_word`, `words[0]`, `words[1]`, and `sentinel`—and checks each at 5,000 and 15,000 ps, for eight positive field/time cases. It constructs `Binding(..., source_verified=True)` only after the pinned source, attributed live excerpt, and decoded trace declarations pass. No association is derived from equal values. The frozen M2-OBS row, its 21 gate IDs, and the accepted GNU body-only null policy are unchanged.

## Pinned evidence and attribution

| Artifact | Size | SHA-256 |
| --- | ---: | --- |
| [`m2_nvc_live_excerpt.json`](../../../tests/fixtures/m2_nvc_live_excerpt.json) | 2,502 bytes | `1a6480e75c4445e38f0fba01e9a89b0c5fb59e5187d012ff5440dfc2a184bdc3` |
| [`m2_parity_nvc_live.fst`](../../../tests/fixtures/m2_parity_nvc_live.fst) | 498 bytes | `7f224614b67459ef52e18b42320362bb01c387c0a29e13cfaeb0010ceaa9f1ca` |
| Converted VCD, generated only during the test | 877 bytes | `a9b48640aa7ade225f5132f5cc0e730957cd94d13032976f53b9f58ef6cbfd7b` |
| `VHDL_CORE` literal in [`test_m2_cross_format_parity.py`](../../../tests/test_m2_cross_format_parity.py) | — | `34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0` |
| `VHDL_WRAPPER` literal in the same file | — | `f6e9da8e0522937d504606e5273360d8b85b9ba11d5c7e6fee5608533fb15284` |
| Neutral config pin | — | `8f5ac0230bcca793d2b7994a1f2220bc762e1006178cb930ded0c6864d2e154a` |
| `/usr/bin/fst2vcd` | — | `727e1d46c9e0163a2e9fe393dfaab5b73f13915d98d433ffbfc3456ba678c622` |

The excerpt attributes its records to native NVC checkpoint `44f28fe` and the accepted saved report at `/tmp/m2-nvc-live-checkpoint/test_m2_nvc_live_visibility0/checkpoint.json`, SHA-256 `b79dc2956c1240110b2357f82bd2a1456348a6550aefb66ff11df922a7f3dbb2`. The supervisor checked that report and the copied FST hashes before committing the excerpt and FST. This test uses the committed files and pinned literals; it does not depend on the temporary report. The excerpt retains path, array bounds, width, visibility, time, and `ReadOnly` labels. It omits bits because value equality cannot establish a binding. These `ReadOnly` labels are attributed to the saved run, not produced by a new trigger in this check.

## Binding basis

The test parses the two VHDL literals without simulation, checks their exact hashes, and verifies the eight-bit `internal_word` and `sentinel` declarations, the `words` range `0 to 1` with eight-bit elements, and the single explicit `processorci_top.u_core : entity work.parity_core` instance with its `clk`, `rst`, `data_in`, and `data_out` port associations. It rejects duplicate JSON keys and requires the excerpt's exact schema, attribution pins, two times, `ReadOnly` labels, core path, four field names, live paths, indexed bounds `[0, 1]`, widths, and visible statuses.

The test runs `/usr/bin/fst2vcd tests/fixtures/m2_parity_nvc_live.fst` once, after checking the converter and FST hashes. Conversion has a five-second timeout and a 16 KiB output file limit. It checks the 877-byte VCD hash, its single `1fs` timescale, and the `vhdl_architecture` scope path `processorci_top.u_core`. The exact selected declarations are:

| Field | VCD path below `processorci_top.u_core` | Width | ID |
| --- | --- | ---: | --- |
| `internal_word` | `internal_word[7:0]` | 8 | `&` |
| `words[0]` | `words[0][7:0]` | 8 | `'` |
| `words[1]` | `words[1][7:0]` | 8 | `(` |
| `sentinel` | `sentinel[7:0]` | 8 | `)` |

Selected paths must each be unique, selected IDs must be distinct among the four selected declarations, and selected indices must fall within the source range. Connected top/core inputs share VCD IDs, including `sys_clk`/`clk` (`!`) and `data_in`/`data_in` (`#`). That observed sharing is not used to infer an alias or binding; an unrelated input sharing a selected ID would not alone invalidate a unique selected internal path. The resulting binding uses each observed live path and its selected VCD path and ID.

## Focused result and limits

The focused suite passed **36 tests** with one bounded conversion: eight positive field/time cases and 28 negative cases. The rejection cases cover changed source or wrapper bytes and declarations or association; altered schema and attribution; changed time, phase, core path, field set, live path, index, width, or status; changed selected VCD path, ID, width, scope, or uniqueness; duplicate JSON keys; and unsupported field or time. A separate synthetic control checked that an unrelated input sharing a selected ID does not block a binding. No simulator was run.

This is a fixture-specific source-to-live-and-trace identity check. It emits no waveform `Candidate`: the current bounded FST reader rejects this NVC trace, and the observation contract's integer-picosecond unit proof cannot represent each `1fs` raw tick. It does not run public `read_batch` on saved records or prove waveform `ReadOnly` phase parity. General generated-wrapper mapping, NVC FST reader support, consumer wiring, and a default format remain open. A later fixture-only NVC public `read_batch` run could use these bindings; this checkpoint is not an M2-OBS acceptance claim.
