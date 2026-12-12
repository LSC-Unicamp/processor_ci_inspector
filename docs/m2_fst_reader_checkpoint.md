# M2-OBS bounded FST reader candidate

This source-only candidate adds `src/fst_observation_reader.py`, a 679 byte
copy of the accepted saved FST, and focused tests. `M2-OBS` remains **Open**
under the existing denominator. No consumer is wired and no default trace
format is selected.

## Pinned evidence and command

The source is `SV_CORE` in `tests/test_m2_cross_format_parity.py`. The test
extracts that literal, writes its bytes to a temporary source file, and
rehashes it. The adapter then rehashes that file and the committed FST before
invoking the converter.

| Input or output | Bytes | SHA-256 |
| --- | ---: | --- |
| `SV_CORE` source | 470 | `c5ae5537ca8eebc339b1058ccc6719a87efe3c02a5c64b3d386e3b2fbd510baf` |
| `tests/fixtures/m2_parity_verilator.fst` | 679 | `150f3c945a6b3bcaeecdba1bd842ec31956128e2f683cd07f9ce30981977e308` |
| `/usr/bin/fst2vcd` | 43,352 | `727e1d46c9e0163a2e9fe393dfaab5b73f13915d98d433ffbfc3456ba678c622` |
| converter stdout VCD | 1,077 | `0e8a436ffba406b279978ebd20380c2cc3cd6a825d91f117cc99c33bb8b28680` |

Actual conversion argv is
`["/usr/bin/fst2vcd", "tests/fixtures/m2_parity_verilator.fst"]`
when called from the repository root; the adapter passes an absolute or
caller supplied FST path as its second argument. The converter is fixed at
`/usr/bin/fst2vcd`, with the hash above. A missing or different binary yields
`unsupported_converter`; no alternate converter is selected. Each call has a
5 second timeout, 4,096 byte source and FST limits, and a 16,384 byte output
file limit enforced in the converter process. The output is read only after a
successful exit and must match the caller's expected converted-VCD hash;
the focused fixture supplies the pinned 1,077 byte hash above. This prevents
a complete-looking prefix of a truncated conversion from supplying a stale
value. Size, timeout, and converter failures return an explicit
reason with no candidate.

Reproduction from the repository root:

```sh
python -m pytest -q tests/test_fst_observation_reader.py
/usr/bin/fst2vcd tests/fixtures/m2_parity_verilator.fst | sha256sum
sha256sum tests/fixtures/m2_parity_verilator.fst /usr/bin/fst2vcd
git diff --check
python -m py_compile src/fst_observation_reader.py tests/test_fst_observation_reader.py
```

The worker's focused run passed **17 tests**. Supervisor review removed
hardcoded fixture source/FST/VCD hashes from the reader path: the caller now
supplies canonical SHA-256 pins, and the adapter verifies the actual bytes.
Two further checks read the real `u_core.data_in` vector from the same FST,
showing that the bounded decoder is not restricted to three hardcoded signal
names; three more reject noncanonical caller pins. The combined focused
reader and fallback-contract run passed **52 tests** (22 reader, 30 contract).
The converter stdout hash and input
file hashes matched the table; diff checks passed. No simulator was run.

## What the adapter establishes

The parser requires one physical `$timescale 1ps`, closed scopes and
`$enddefinitions`, one exact declaration for the requested observed path,
one unique identifier, `logic` or `wire` width 8 and `[7:0]`. The caller gives the logical
binding and the expected VCD identifier. The reader checks those facts in
the converted trace; it does not infer an alias from similar names or equal
values. For the pinned source, its hash proves `logic [7:0] words [0:1]`,
so indices 0 and 1 are accepted with exact paths
`processorci_top.u_core.words.words[0]` and `[1]`. Other source-verified
eight-bit vectors with exact VCD paths and IDs can use this bounded reader.
The explicit binding may
map these to the Cocotb live paths `processorci_top.u_core.words[0]` and
`[1]`. **The source-to-logical binding itself remains caller verified.**

The parser accepts only the measured two-state VCD subset. It checks every
selected identifier event, refuses multiple selected events at one raw tick,
and uses the latest value at or before the requested tick. On success it
returns a `waveform` `Candidate` carrying the actual VCD path and identifier,
raw tick, `time_ps`, `time_unit_ps_proofs=(1,)`, and phase
`settled-at-timestamp` with its proof flag set only for this restricted
settled interpretation. It never claims a `ReadOnly` or delta phase.

| Time (ps) | `internal_word` | `words[0]` | `words[1]` |
| ---: | --- | --- | --- |
| 5,000 | `00000000` | `00000000` | `01010101` |
| 15,000 | `10100011` | `10100011` | `01011100` |

All six required internal candidates selected through `select_observation` as waveform values
with known mask `11111111`. The same waveform candidates supplied alone to
`ReadOnly` requests remained unresolved with `phase_mismatch`.

## Negative outcomes and limits

Small in-memory VCD strings exercised missing and conflicting timescales,
missing and duplicate paths, duplicate and mismatched identifiers, wrong
width/range, missing value, invalid bits, truncated definitions, and two
events for one selected identifier at a timestamp. File tests exercised
wrong source and FST hashes, a different expected VCD hash, unsupported
converter hash, and input/output limits. Converter failure and timeout were
simulated; a successful converter returning different or truncated bytes
yielded `unsupported_conversion`. Parser errors remain distinct from `missing_path` and
`missing_value`; every rejection has no candidate. These synthetic cases
are not observed backend defects.

The reader still trusts the caller to verify the logical-to-source binding
and to supply trustworthy expected hashes; it verifies file bytes and VCD
declarations, not the HDL meaning of an arbitrary binding. Its 4,096-byte
source/FST and 16,384-byte VCD limits permit only small traces.
This two-state fixture does not establish FST `X/Z/U` behavior, general alias
identity, phase equivalence, GHW/NVC support, or behavior for larger VCD
syntax. GPR, interface, Datapath, Forwarding, and ISA consumers remain
unwired. The accepted HDL and License gates, fixed 21 IDs, and GNU body-only
null policy are unchanged.
