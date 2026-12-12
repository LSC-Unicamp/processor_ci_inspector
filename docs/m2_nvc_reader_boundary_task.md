# M2-OBS saved NVC FST reader boundary

**Status:** prepared from accepted Inspector `fd23ad0` under the original
frozen `M2-OBS` row. This is a source-only compatibility and representation
check. It does not select a default format, establish a production NVC reader,
or close the gate. Keep the 21 gate IDs and the accepted GNU body-only null
policy unchanged.

## Concrete question

The accepted NVC checkpoint `c32387e` produced an actual 492-byte FST and an
877-byte converted VCD. The VCD declares `1fs` time, `vhdl_architecture`
scopes, vector bounds in reference names, shared IDs for connected inputs,
two distinct indexed `words` IDs, and an eight-bit `U` sentinel. The current
`src/fst_observation_reader.py` accepts a small Verilator subset with `1ps`,
separate `[7:0]` bounds, unique IDs and two-state bits; the observation
contract represents waveform time units as integer picoseconds. Which exact
conditions prevent the saved NVC capture from yielding a source-bound,
settled candidate through the existing reader, and which are merely
fixture-specific metadata? Use the saved bytes to answer this before a
production extension ticket.

## Owned files and immutable evidence

- Own only new `tests/test_m2_nvc_reader_boundary.py` and
  `docs/m2_nvc_reader_boundary_checkpoint.md`. The 492-byte
  `tests/fixtures/m2_parity_nvc.fst` is committed with this brief, copied
  byte-for-byte from the accepted saved trace. Treat it as immutable; if its
  hash differs, stop and report the dependency rather than regenerating it
  with a simulator.
- Expected raw FST SHA-256 is
  `ceaf59ecd89a0a14f1cbab0f65412aa2b9bd38652afdde77c2d3fe3ed064cdc3`.
  Pinned `/usr/bin/fst2vcd` SHA-256 is
  `727e1d46c9e0163a2e9fe393dfaab5b73f13915d98d433ffbfc3456ba678c622`.
  The accepted conversion is 877 bytes, SHA-256
  `91b0ebb2eaaa9cd3ecb3c7ab3fbbdf546fcd039b19baa5437015efe07aabacfe`.
  `VHDL_CORE` in `tests/test_m2_cross_format_parity.py` is SHA-256
  `34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0`;
  its wrapper is SHA-256
  `f6e9da8e0522937d504606e5273360d8b85b9ba11d5c7e6fee5608533fb15284`.
  Recheck all available bytes. Keep the original saved report and its known
  final-versus-peak-size annotation intact.
- Do not edit the FST/GHW readers, contract, provider, live adapter, core
  fixture, `main.py`, ledger, checklist, or simulator sources. The supervisor
  reviews and updates the frozen ledger after integration.

## Finite acceptance

1. Convert the committed FST with only the pinned `fst2vcd` binary under the
   existing five-second and 16 KiB output bounds. Verify the converted bytes
   against the accepted hash, then inventory exact declarations, IDs, widths,
   reference names, timescale and selected events at 5,000 and 15,000 ps.
   Confirm the two `words` element IDs, known vector values and `U` sentinel
   from those bytes; record the three connected-input shared IDs without
   inferring aliases from equal values.
2. Exercise the current bounded FST reader with an explicit **fixture-only**
   `Request`/`Binding` and the committed FST. Record its actual unresolved
   reason. Audit the parser and observation contract to list independent
   incompatibilities and their order of detection: scope kind, 1 fs unit
   versus integer-ps proof, range placement, indexed path convention, shared
   IDs and unknown-state bits. Distinguish conditions on selected internal
   paths from conditions elsewhere in the trace. Do not mark a caller's
   `source_verified=True` as independent source-binding proof.
3. Add small pure negative controls against a test-only copy of the converted
   VCD: changed path or ID, duplicate selected declaration, changed time or
   selected value, and changed `U` state. The test must fail if a selected
   value silently becomes zero, if different indexed elements collapse into
   one ID, or if a wrong source/FST/converter hash is accepted. Keep parser
   negatives separate from observed backend failures.
4. Record the exact smallest safe follow-up decision: either a finite
   representation change with the proof it would need, or an explicit
   unsupported boundary. Do not implement a general VCD normalizer or
   synthesize a `ReadOnly`/delta phase from the saved waveform. Do not select
   NVC FST as the default or wire a module consumer. `M2-OBS` stays Open.

## Resource budget

**Source-only; no simulator slot.** At most two bounded conversions of the
committed FST, focused tests for this new module plus existing reader/contract
tests only if directly affected, and diff/syntax checks. No NVC, GHDL or
Verilator build, no broad suite and no 202-key collection. Wrapper may use
the exclusive simulator slot concurrently.
