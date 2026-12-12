# M2-OBS observation fallback contract checkpoint

This source-only slice adds `src/observation_contract.py` as a producer-neutral
selection rule. A caller supplies a source-verified binding from one logical
signal to exact live and waveform paths, index, width, and waveform element
IDs. It also supplies candidate phase proof and, for waveform values, one
verified physical time unit and raw timestamp. The contract cannot establish
those facts from names or equal bits. It returns the selected candidate and
every rejected candidate's reason.

The focused cases embed the reviewed records from the accepted GHDL live
checkpoint `894ada8` and Verilator live checkpoint `9f5bbb2`. Exact source and
trace SHA-256 pins are:

| Producer | Source core | Same-run trace |
| --- | --- | --- |
| SystemVerilog / Verilator | `c5ae5537ca8eebc339b1058ccc6719a87efe3c02a5c64b3d386e3b2fbd510baf` | FST `150f3c945a6b3bcaeecdba1bd842ec31956128e2f683cd07f9ce30981977e308` |
| VHDL / GHDL | `34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0` | GHW `de5e1f1ab1fb901080288b4822ccc0eac97b43312861045d95dc531e19319427` |

Both 5,000 and 15,000 ps values are checked for `internal_word`, `words[0]`,
and `words[1]` in both formats, plus the GHW `sentinel`. The values are
`00000000`/`10100011`, `00000000`/`10100011`, and
`01010101`/`01011100` respectively. GHW `sentinel` remains `UUUUUUUU`
with mask `00000000`; known eight-bit values have mask `11111111`. The
reviewed alphabet is `0/1/U/X/Z/W/L/H/-`, with only `0/1` marked known.
FST vector IDs `-`, `.`, `/` and GHW bit ID spans `#19–#50` are bound to their
respective paths. In particular, FST's `u_core.words.words[0]` and Cocotb's
`u_core.words[0]` are distinct observed paths in one explicit binding.

For `settled-at-timestamp`, a verified waveform value wins; an exact-phase
verified live value can serve as fallback. For `ReadOnly`, the currently
settled FST/GHW value is rejected with `phase_mismatch`; verified live
evidence is selected when present. A synthetic same-timestamp request with
only settled waveform evidence is unresolved. If valid candidates for one
phase disagree, the result is unresolved with `value_conflict` for each.

Focused negatives exercise `source_mismatch`, `path_mismatch`,
`index_mismatch`, `time_mismatch`, `width_mismatch`,
`ambiguous_element_ids`, `time_unit_absent`, `time_unit_conflict`,
`missing_handle`, `phase_unverified`, `unsupported_phase`,
`unverified_binding`, `no_candidate`, and `invalid_bits`. Equal bits at a different path
still yield `path_mismatch`; they do not establish an alias. These are
contract cases using saved records, not new simulator or reader evidence.

Supervisor review also rejects empty/noncanonical source digests, missing
binding paths, and unsupported runtime candidate source kinds. These
checks guard the boundary even when callers bypass Python type hints.

Run only the focused source check:

```sh
PYTHONDONTWRITEBYTECODE=1 python -m pytest -q tests/test_observation_contract.py
```

The worker run passed **29 tests**; after the supervisor provenance guard,
the focused rerun passed **30 tests**. Syntax and diff checks also passed.
No simulator was compiled or run. `M2-OBS` remains Open for indexed transitions, real FST/GHW
decoder integration, alias/source mapping, phase proof, NVC native format,
and measured format selection. This slice makes no production decoder,
default format, or module algorithm change.
