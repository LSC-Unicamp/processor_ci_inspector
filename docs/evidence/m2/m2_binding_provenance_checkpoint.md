# M2-OBS pinned binding provenance checkpoint

The two accepted parity captures support fixture-specific source-to-observation bindings for `u_core.internal_word`, `u_core.words[0]`, `u_core.words[1]`, and the VHDL-only `u_core.sentinel`. This check does not change the frozen M2-OBS gate or its 21 IDs.

## Attributed live excerpt

[`m2_binding_live_excerpt.json`](../../../tests/fixtures/m2_binding_live_excerpt.json) is a 5,276-byte extraction of the visible internal handle records at 5,000 and 15,000 ps. Its SHA-256 is `517817a7f5b1390f0b49838309bb50a00139e4ca419b33e6fcb65e77dbb24998`. It preserves the original field labels, paths, index or bounds fields, width fields, and visibility status. It omits the saved bits, ports, comparisons, commands, and absolute temporary paths because none establish binding identity.

| Frontend | Accepted checkpoint | Saved report SHA-256 | Source SHA-256 | Wrapper SHA-256 | Trace SHA-256 and size |
| --- | --- | --- | --- | --- | --- |
| Verilator | `9f5bbb2` | `1da5fda05b2fac7d5ba8a82d7ec6dafcb531a3af84a18f80effcb3901d113fbf` | `c5ae5537ca8eebc339b1058ccc6719a87efe3c02a5c64b3d386e3b2fbd510baf` | `942c262e5d7090213f904edc7d6336669886969f3c1b62fb8cd7490a76cdc827` | `150f3c945a6b3bcaeecdba1bd842ec31956128e2f683cd07f9ce30981977e308`, 679 bytes |
| GHDL | `894ada8` | `9f078744cff7f09e30b00bc6c495e2bdf8e27006f77d67c46fe41d356ec4d19a` | `34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0` | `f6e9da8e0522937d504606e5273360d8b85b9ba11d5c7e6fee5608533fb15284` | `de5e1f1ab1fb901080288b4822ccc0eac97b43312861045d95dc531e19319427`, 803 bytes |

The saved reports were rehashed at `/tmp/m2-verilator-live-visibility-run/test_m2_verilator_live_visibil0/checkpoint.json` and `/tmp/m2-ghdl-live-visibility-run/test_m2_ghdl_live_visibility0/checkpoint.json` before extraction. The committed test uses only the excerpt, source literals, and committed trace fixtures; it has no `/tmp` dependency.

## Binding basis

The test extracts literal bytes from [`test_m2_cross_format_parity.py`](../../../tests/test_m2_cross_format_parity.py) and checks all four source pins. Exact fixture assertions check the eight-bit declarations, array bounds `0:1` and `0 to 1`, and the `processorci_top` wrapper's explicit `u_core` instance of `parity_core`. Both live records must contain exactly the expected fields and paths with width eight and bounds `[0, 1]` for array fields.

The bounded readers decode the committed trace declarations. FST declares `processorci_top.u_core.internal_word` with ID `-`, and array elements under `processorci_top.u_core.words.words[0]` and `words.words[1]` with IDs `.` and `/`. Cocotb's live paths are `processorci_top.u_core.words[0]` and `words[1]`; the extra FST `words` is an array scope in this capture. GHW declares `/processorci_top/u_core/internal_word` as IDs `#19`–`#26`, `/processorci_top/u_core/words` as a 16-element declaration split into `words[0]` IDs `#27`–`#34` and `words[1]` IDs `#35`–`#42`, and `/processorci_top/u_core/sentinel` as IDs `#43`–`#50`. The GHW index comes from its declared array range and selected element-ID slice, since both elements share the `/words` trace path.

The mapping is accepted only when source and wrapper bytes, checkpoint attribution, exact live metadata at both times, committed trace digest, and the reader's decoded path and identifiers all agree. Equal bit values and port-ID sharing are not used to infer aliases. Rejection returns no verified binding or candidate; there is no default value.

## Focused result and limits

Command: `python -m pytest -q tests/test_m2_binding_provenance.py` — **21 passed**. Positive cases cover 14 field/time bindings; negative cases cover altered core or wrapper bytes, changed instance association, swapped indices, wrong live path or width, duplicate or missing excerpt fields, duplicate JSON keys, and wrong trace path or ID.

This is fixture-specific binding evidence only. General generated-wrapper mappings, alias identity, `ReadOnly` waveform phase, NVC, production consumer and fallback wiring, and waveform format choice remain open under M2-OBS.
