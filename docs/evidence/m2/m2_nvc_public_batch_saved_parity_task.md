# M2-OBS pinned NVC public-batch saved-trace comparison

**Status:** prepared from accepted Inspector `4cfc0b0`. This is a source-only
comparison of the accepted NVC public `read_batch` run with its **same-run**
FST. It measures settled values and known masks. It does not equate waveform
`settled-at-timestamp` with Cocotb `ReadOnly` or prove a delta-cycle phase.
`M2-OBS` stays Open with 21 fixed gate IDs and the GNU body-only null policy.

## Concrete question and evidence boundary

The accepted public NVC run `89c6020` recorded eight exact live `ReadOnly`
candidates at 5,000 and 15,000 ps, including the all-`U` sentinel. Its
504-byte FST and run log existed only in scratch. The new bounded NVC FST
reader `1cb3d9a` has been exercised against a **different** 498-byte run.
Can the reader decode the public run's own FST for the four source-bound
internal vectors, and do all eight saved settled values and known masks equal
the attributed live records at those timestamps? Report value equality and
the separate phase labels; retain `ReadOnly` waveform rejection.

The supervisor copied these immutable bytes from the accepted public run
scratch tree into the branch alongside this brief. They are not worker output:

| File under `tests/fixtures/` | Bytes | SHA-256 |
| --- | ---: | --- |
| `m2_nvc_public_batch_trace.fst` | 504 | `e2f551a18d17a0c28266c2963f78f2efd691fbbbc7c08b5831e8b172a7cd9340` |
| `m2_nvc_public_batch_trace.vcd` | 877 | `1f6bb2ff4b8d53f78790879aee886c5de2c60b53d67b90b3a376ca56bbf09e43` |
| `m2_nvc_public_batch_checkpoint.json` | 8,214 | `244936fda464161bff8b545c4ef6aaa265420be2acea386120e2048169e627fa` |
| `m2_nvc_public_batch_run.log` | 7,634 | `3432dbc6bdbff69ab3a9a5185f0b6632315951ed119b5386a8246ef36537adf4` |
| `m2_nvc_public_batch_cocotb.xml` | 831 | `0e2b75a7ec020a12cd0dbe72f0ac089f30d60166b6ae3f03e245923c4693a8d0` |

The VCD was converted once during brief preparation with the bounded
`/usr/bin/fst2vcd`, SHA-256
`727e1d46c9e0163a2e9fe393dfaab5b73f13915d98d433ffbfc3456ba678c622`.
The checkpoint reports pinned NVC
`d3aa823ab66419f6a962c51a4a06f9e061f4800db104ff479ccd6d38e2567ea0`,
Cocotb 2.1.0, source
`34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0`,
wrapper `f6e9da8e0522937d504606e5273360d8b85b9ba11d5c7e6fee5608533fb15284`,
config `8f5ac0230bcca793d2b7994a1f2220bc762e1006178cb930ded0c6864d2e154a`,
Makefile `806bef6019b6891bffa05bed60d1d82bea8f57db1c2b34f892c3aa9540c25aff`,
and generated case
`3b1a04bb43df5342406fe86f9a240f7742118904d12984f94eb410d142679af5`.
The checkpoint's saved argv, XML summary and log hash must agree with the
committed raw XML/log, including exactly two `M2_NVC_BATCH_JSON=` rows.
The raw log contains three simulator-generated trailing-space lines; keep
its bytes unchanged and check its SHA rather than rewriting those lines.

## Ownership and finite acceptance

- Own only new `tests/test_m2_nvc_public_batch_saved_parity.py` and new
  `docs/m2_nvc_public_batch_saved_parity_checkpoint.md`. The five fixtures
  above are already committed and must remain byte-identical. Do not edit
  production readers, provider, contract, live adapter, prior tests, ledger,
  checklist, generated wrapper or source checkout. If a production defect is
  proven, report the exact blocker for a separately reviewed correction.
- Verify all five file hashes and the checkpoint's source/tool/report pins.
  Parse the two attributed live rows from the **raw log**, require that they
  exactly equal the checkpoint's `live` entries, and check one passing XML
  case. Reject missing/extra/duplicated rows, stale or changed pins, wrong
  time, source/path/index/width/phase, malformed bits and inconsistent masks.
  Use the accepted VHDL declaration and `u_core` instance checks in
  `tests/test_m2_nvc_binding_provenance.py`; verify the **new** VCD declares
  each selected path once with the expected unique ID and range. The older
  498-byte run excerpt may support fixture binding construction but cannot
  substitute for the new run's raw live log or trace declarations.
- Use `parse_vcd` on the committed VCD for all four fields at both times,
  with source-bound requests and exact selected IDs `&`, `'`, `(`, `)`.
  Assert the candidate is `settled-at-timestamp`, carries raw 1 fs ticks,
  exact path/index/width/source and a valid fs proof. Independently parse
  the eight live records as `ReadOnly` candidates and select each against
  the same binding; compare **bits and known masks** only after both sources
  pass their own contract checks. Expected known masks are `11111111` for
  the three known fields and `00000000` for the `U` sentinel at both times.
  A waveform-only `ReadOnly` request must remain unresolved with
  `phase_mismatch`; equal bits do not upgrade waveform phase.
- At most one new bounded `read_observation` conversion of the committed
  FST may check that the reader obtains the committed VCD hash and one
  selected vector. All other positives and mutations use committed VCD
  bytes in memory. Include fail-closed controls for changed raw FST/VCD
  pin, selected ID/path/index/width, altered live bits or unknown mask,
  swapped time/phase, duplicate log row, and same-time selected waveform
  event. Preserve separate reader and selection reasons. If the same-run
  evidence does not agree, report exact affected fields rather than
  editing the fixture or inferring an alias.
- Run the new focused suite and directly implicated existing NVC reader,
  contract and provider tests that do not add conversions. Record exact
  commands, hashes, eight outcomes, negative results and limits. Do not
  rerun the native simulator or the 202-key collection.

## Resource budget and remaining limits

**Source-only; no simulator slot.** The brief preparation used one bounded
conversion. The worker may use at most one additional conversion of the
committed 504-byte FST and otherwise only in-memory parsing and focused
tests. This comparison cannot establish waveform `ReadOnly`/delta parity,
general generated-wrapper binding, alias identity, module consumer wiring,
or a default capture format. Keep those as explicit `M2-OBS` limits.
