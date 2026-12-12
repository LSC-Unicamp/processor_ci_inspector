# M2-OBS bounded NVC FST reader extension

**Status:** prepared from accepted Inspector `98cf8e6` under the frozen
`M2-OBS` row. This is a source-only extension of the existing bounded FST
reader for the one pinned NVC parity capture. It is not a general VCD
normalizer, source-binding algorithm, waveform `ReadOnly`/delta proof,
format default, module consumer, or new gate. Preserve the 21 IDs and the
accepted GNU body-only null policy.

## Concrete question

The saved NVC reader boundary `95b19aa` reports `malformed_vcd` for the
accepted NVC FST. Its measured differences from the supported Verilator
subset are `vhdl_architecture` scopes, repeated IDs on connected **input**
declarations, vector bounds inside reference names, indexed names ending
`[index][7:0]`, a `1fs` timescale, and `U` events. Exact fs time proof is
now accepted in `src/observation_contract.py` at `5e547fb`. Can the
existing `src/fst_observation_reader.py` decode the **selected four unique
internal IDs** from this pinned NVC capture into truthful
`settled-at-timestamp` candidates while keeping its Verilator rules and
ambiguity rejections intact?

## Ownership and immutable pins

- Own only `src/fst_observation_reader.py`, new
  `tests/test_m2_nvc_fst_reader.py`, and new
  `docs/m2_nvc_fst_reader_checkpoint.md`. Do not edit the observation
  contract, provider, GHW reader, live adapter, existing tests/fixtures,
  ledger/checklist, `main.py`, source checkouts or external schemas. The
  supervisor will review and update the frozen ledger.
- Use committed `tests/fixtures/m2_parity_nvc_live.fst`, 498 bytes,
  SHA-256
  `7f224614b67459ef52e18b42320362bb01c387c0a29e13cfaeb0010ceaa9f1ca`,
  and its committed 877-byte VCD,
  `tests/fixtures/m2_parity_nvc_live.vcd`, SHA-256
  `a9b48640aa7ade225f5132f5cc0e730957cd94d13032976f53b9f58ef6cbfd7b`.
  The converter `/usr/bin/fst2vcd` is SHA-256
  `727e1d46c9e0163a2e9fe393dfaab5b73f13915d98d433ffbfc3456ba678c622`.
  Core VHDL is SHA-256
  `34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0`;
  wrapper is
  `f6e9da8e0522937d504606e5273360d8b85b9ba11d5c7e6fee5608533fb15284`.
  Derive the four fixture-specific `Binding` records from accepted
  `tests/test_m2_nvc_binding_provenance.py` and its committed 2,502-byte
  excerpt, SHA-256
  `1a6480e75c4445e38f0fba01e9a89b0c5fb59e5187d012ff5440dfc2a184bdc3`.
  These exact pins are test evidence, not generic source inference.

## Finite acceptance

1. Preserve the existing bounded converter invocation, file size limits,
   caller source/FST/VCD hash verification, timeout and explicit failure
   reasons. Support only two measured declaration modes:
   (a) current Verilator `1ps` with `module`/`sv_array` scopes, separate
   `[7:0]` vector range token and its existing two-state behavior; and
   (b) pinned NVC `1fs` with `vhdl_architecture` scopes and `[7:0]`
   embedded in the exact selected reference name. Reject mixed scope,
   range or timescale forms rather than guessing a normalization.
2. For NVC, permit repeated IDs on **unselected** connected-input
   declarations, but require each selected internal path to have exactly
   one declaration and its selected ID to occur on no other path. Preserve
   `duplicate_path`, `duplicate_identifier`, wrong ID, width and index
   rejection for selected signals. Accept an indexed NVC path ending
   `[0][7:0]` or `[1][7:0]` only when it matches the explicit request and
   fixture binding; preserve the current Verilator terminal `[index]`
   convention. Never derive an alias from a shared ID or equal value.
3. Parse the NVC event subset without converting unknown `U` to zero.
   Its selected `sentinel` must return eight `U` bits and known mask
   `00000000` through `select_observation`; the other three selected
   internal vectors return their exact known bits at 5,000 and 15,000 ps.
   Keep one selected event per physical timestamp; repeated selected
   events at the same tick remain `ambiguous_events`. Reject malformed
   bits, lengths, IDs and unsupported states explicitly. Do not weaken
   current Verilator two-state tests by accepting new unknown values in
   that mode without evidence.
4. Emit a waveform `Candidate` with exact selected path/ID, index and
   width, `phase="settled-at-timestamp"`, `time_ticks` equal to the raw
   NVC tick 5,000,000 or 15,000,000, and
   `time_unit_fs_proofs=(1,)` with an empty ps proof. For the legacy
   Verilator mode retain `time_unit_ps_proofs=(1,)` and the previous
   candidate fields. In both modes, a waveform-only `ReadOnly` request
   must remain unresolved. This does **not** establish NVC waveform
   `ReadOnly` or delta equivalence.
5. Use the committed VCD for in-memory positive/negative parser cases
   covering all four fields at two times and mutations of selected path,
   ID, width, index, timescale, scope, range, `U` bits, repeated selected
   event and missing earlier value. Exercise the real pinned FST
   conversion at most twice in the new focused suite: one reader call
   and, if useful, one explicit `observation_provider.observe` call with
   an exact fixture binding. Prove the provider selects settled NVC bits
   and preserves `U` known mask, while retaining reader-versus-selection
   failure reasons. Re-run directly implicated existing Verilator reader,
   contract and provider tests; adjust production code only for a
   demonstrated incompatibility. No simulator run.
6. Document exact commands, hashes, positive/negative results, any
   Verilator compatibility issue and limits. If the measured NVC subset
   cannot be accepted without relaxing selected-ID or time proof, report
   the first exact blocker and leave NVC unsupported. General generated
   wrapper binding, shared aliases, waveform phase, module consumers and
   default format remain open under `M2-OBS`.

## Resource budget

**Source-only; no simulator slot.** At most two conversions of the pinned
NVC FST in the new suite, plus directly implicated existing Verilator
reader/contract/provider tests and diff/syntax checks. No NVC, GHDL or
Verilator build, broad suite or collection pass. Wrapper may use its
simulator slot concurrently.
