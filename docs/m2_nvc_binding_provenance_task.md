# M2-OBS pinned NVC fixture binding provenance

**Status:** prepared from accepted Inspector `2727f7d` under the frozen
`M2-OBS` row. This is a source-only, fixture-specific source-to-live-and-trace
binding check. It does not establish general generated-wrapper mappings,
public NVC `read_batch` phase behavior, waveform `ReadOnly` equivalence,
NVC FST reader support, consumer wiring, or a default format. Keep the 21
gate IDs and accepted GNU body-only null policy unchanged.

## Concrete question

The native NVC checkpoint `44f28fe` observed four live internal paths at
5,000 and 15,000 ps after its own Cocotb `ReadOnly` trigger, and recorded a
same-run FST with corresponding VCD declarations. Its `_sample` calls used
caller-supplied `Binding.source_verified=True`. Can a finite source-only
check justify **those four fixture bindings** from exact core and wrapper
declarations, an attributed live excerpt, and the decoded same-run trace
IDs without deriving any association from equal values? The existing
GHDL/Verilator provenance test does not include NVC.

## Owned files and pinned evidence

- Own only new `tests/test_m2_nvc_binding_provenance.py` and
  `docs/m2_nvc_binding_provenance_checkpoint.md`. The supervisor has
  committed the immutable 498-byte
  `tests/fixtures/m2_parity_nvc_live.fst` and
  `tests/fixtures/m2_nvc_live_excerpt.json` with this brief. Do not edit
  those fixtures, existing provenance tests, production `src/`, other M2
  tests/docs, ledger/checklist, source checkouts or schemas. Stop on any
  changed pin; do not rerun NVC or reconstruct the trace.
- The FST SHA-256 is
  `7f224614b67459ef52e18b42320362bb01c387c0a29e13cfaeb0010ceaa9f1ca`.
  The excerpt is 2,502 bytes, SHA-256
  `1a6480e75c4445e38f0fba01e9a89b0c5fb59e5187d012ff5440dfc2a184bdc3`.
  It was derived only from the accepted saved report at
  `/tmp/m2-nvc-live-checkpoint/test_m2_nvc_live_visibility0/checkpoint.json`,
  SHA-256
  `b79dc2956c1240110b2357f82bd2a1456348a6550aefb66ff11df922a7f3dbb2`.
  The excerpt retains checkpoint revision, report/source/wrapper/config/trace
  digests and exact per-time path, index range, width and visibility status;
  it deliberately omits bits because equal values cannot prove binding.
  The supervisor checked the report and copied FST hashes before committing.
- `VHDL_CORE` and `VHDL_WRAPPER` literals in
  `tests/test_m2_cross_format_parity.py` are respectively SHA-256
  `34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0`
  and `f6e9da8e0522937d504606e5273360d8b85b9ba11d5c7e6fee5608533fb15284`.
  The neutral config pin is
  `8f5ac0230bcca793d2b7994a1f2220bc762e1006178cb930ded0c6864d2e154a`.
  The pinned `/usr/bin/fst2vcd` SHA-256 is
  `727e1d46c9e0163a2e9fe393dfaab5b73f13915d98d433ffbfc3456ba678c622`;
  its accepted conversion of this FST was 877 bytes, SHA-256
  `a9b48640aa7ade225f5132f5cc0e730957cd94d13032976f53b9f58ef6cbfd7b`.

## Finite acceptance

1. Parse the exact VHDL source literals without executing a simulator.
   Verify the eight-bit `internal_word` and `sentinel` declarations, the
   `words` array range `0 to 1` with eight-bit elements, and the single
   explicit `processorci_top.u_core : entity work.parity_core` instance and
   port associations. Require exact source and wrapper hashes; a changed
   declaration or instance must yield **no binding**.
2. Parse the committed excerpt with duplicate-key rejection. Require its
   exact schema, checkpoint/report/source/wrapper/config/trace pins, two
   times and `ReadOnly` labels, `u_core` path, four field names, each exact
   live path, `[0, 1]` bounds for indexed fields, width eight and visible
   status. A stale or missing field, changed path/index/width, conflicting
   duplicate key or altered attribution must yield no binding. This is
   attributed metadata from the accepted run, not a fresh phase trigger.
3. Convert the committed FST at most once with the pinned `fst2vcd`, a
   five-second timeout and 16 KiB output cap. Require its exact size/hash,
   one `1fs` timescale, `vhdl_architecture` scope path, and unique selected
   declarations: `internal_word[7:0]` ID `&`, `words[0][7:0]` ID `'`,
   `words[1][7:0]` ID `(`, and `sentinel[7:0]` ID `)`, all width eight.
   Check the selected indices against the source range. Connected top/core
   inputs share VCD IDs; record that fact, but do not infer an alias or
   reject an otherwise unique selected internal ID solely because an
   unrelated input shares one. A changed selected path, ID or width must
   yield no binding.
4. Construct a `Binding` with `source_verified=True` only for an exact
   matching fixture field, using the observed live path and VCD path/ID.
   Test all four fields at both times, plus source/wrapper, excerpt,
   path/index/width/ID and duplicate-key negatives. Do not emit waveform
   `Candidate` values: the current bounded FST reader rejects this NVC
   trace, and the observation contract's integer-picosecond unit proof
   cannot represent each 1 fs raw tick. Do not run `read_batch` from saved
   records or claim waveform phase parity.
5. Document the precise positive/negative denominator, artifact hashes,
   conversion command, attribution and remaining limits. The result may
   support a later **fixture-only** NVC public `read_batch` run; it is not a
   general binding algorithm or an M2-OBS acceptance claim.

## Resource budget

**Source-only; no simulator slot.** At most one bounded conversion of the
committed FST, focused new tests and directly implicated existing provenance
tests, plus syntax/diff checks. No NVC/GHDL/Verilator run, broad suite or
collection pass. Wrapper may use its exclusive simulator slot concurrently.
