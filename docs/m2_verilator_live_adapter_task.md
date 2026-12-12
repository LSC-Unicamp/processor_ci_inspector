# M2-OBS bounded Verilator live-adapter check

**Status:** prepared from accepted Inspector `81968dd` under the existing
frozen `M2-OBS` row. This test-only check measures the accepted live adapter
on the second installed frontend. It does not introduce a new gate, modify
the adapter, choose a default waveform format, or enter M3. Preserve the 21
IDs and accepted GNU body-only null policy.

## Concrete question

The live adapter at `0cc3d59` captured exact GHDL `ReadOnly` candidates.
Supervisor guard `67229f7` removed public callback injection after that
GHDL run, and its pure tests pass. The accepted Verilator checkpoint
`9f5bbb2` independently exposed three internal handles through VPI/GPI.
Does the current adapter, with its built-in Cocotb `ReadOnly()` trigger,
capture those same three indexed/live signals and preserve exact source,
path, index, width and time under one current Verilator run?

## Ownership and pins

- Own only new `tests/test_m2_verilator_live_adapter.py` and
  `docs/m2_verilator_live_adapter_checkpoint.md`. Do not edit
  `src/live_observation_reader.py`, the provider/contract/readers,
  existing tests, `main.py`, Makefile routing, source checkouts,
  ledger/checklist or external contracts. Supervisor reviews the result
  and updates the frozen ledger separately.
- Use the pinned `SV_CORE` and `SV_WRAPPER` literals from
  `tests/test_m2_cross_format_parity.py`, with SHA-256
  `c5ae5537ca8eebc339b1058ccc6719a87efe3c02a5c64b3d386e3b2fbd510baf`
  and `942c262e5d7090213f904edc7d6336669886969f3c1b62fb8cd7490a76cdc827`.
  The accepted neutral config SHA-256 is
  `01ca1e33fe490e178f4abb113d472509060f35df8f6185ac89894314c04bdff3`.
  Same-run FST should remain 679 bytes with SHA-256
  `150f3c945a6b3bcaeecdba1bd842ec31956128e2f683cd07f9ce30981977e308`;
  its converted VCD SHA-256 is
  `0e8a436ffba406b279978ebd20380c2cc3cd6a825d91f117cc99c33bb8b28680`.
  Treat mismatched bytes as a changed fixture, not a successful parity
  result. Use `/usr/bin/verilator` 5.054 and the pinned Cocotb 2.1.0
  environment `/tmp/hdl4b-cocotb-2.1`; record actual versions.
- Derive only `u_core.internal_word`, `u_core.words[0]` and
  `u_core.words[1]` bindings from the reviewed parity fixture provenance
  at `9e1cb22` before the run. Pass the exact paths, `[0, 1]` array range,
  source digest and reviewed live/trace identities to Cocotb. Do not set
  `source_verified=True` on an invented mapping or infer aliases from
  matching bits. This proof is fixture-specific.

## Finite acceptance

1. Make one opt-in focused Verilator/Cocotb build and run with the neutral
   generated Makefile, `--trace-fst`, VPI visibility flags and FST capture.
   Record actual compile argv, command, XML, log, source/wrapper/config/
   Makefile/Cocotb module hashes and FST bytes/hash. Keep a 90-second
   outer timeout and no broad collection.
2. At 5,000 and 15,000 ps after the reset/clock stimuli used in the
   accepted checkpoint, call the unchanged live adapter once per checkpoint
   for the three fields. Require the actual `ReadOnly` phase, exact
   simulator time, handle `_path`, declared eight-bit width, array range
   `[0, 1]`, element index and selected bits. Expected bit triples are
   `00/00/55` and `A3/A3/5C`; all known masks are `11111111` for this
   two-state fixture. Return no candidate on any missing or mismatched
   identity. XML must contain one passing Cocotb case.
3. Feed each live candidate through `select_observation` for its
   `ReadOnly` request; it must select `live`. For a matching `ReadOnly`
   request, the bounded FST reader's same-time settled candidate alone
   must remain unresolved with `phase_mismatch`. Reuse the existing
   15 pure live-adapter negatives as a focused regression, without
   broadening the test corpus.
4. Report exact pins and limits. This run verifies the adapter on one
   Verilator fixture and exercises the post-review ReadOnly guard; it does
   not prove general generated-wrapper binding, alias identity, waveform
   delta/ReadOnly equivalence, NVC, unknown-state FST support, transition
   queries, module consumer wiring or a default format. `M2-OBS` remains
   Open.

## Resource budget and dependency

**Exclusive simulator slot required:** at most one Verilator compile and
one short Cocotb run, plus the focused 15 pure tests, saved-artifact
inspection and diff/syntax checks. No GHDL/NVC build, real core or 202-key
collection. Wrapper currently owns the slot for its corrected SV AXI reset
fixture; dispatch only after its supervisor releases that slot. If the
pinned version, visible handle or FST byte identity fails, report that
first discrepancy and stop rather than widening the run.
