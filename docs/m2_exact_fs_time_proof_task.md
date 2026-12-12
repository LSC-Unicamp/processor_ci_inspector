# M2-OBS exact femtosecond waveform time proof

**Status:** prepared from accepted Inspector `8ca1ef6` under the frozen
`M2-OBS` row. This is a source-only contract increment for exact physical
time. It does not add an NVC FST reader, prove waveform `ReadOnly`/delta
phase or aliases, establish general source binding, wire consumers, or
choose a default format. Keep 21 gate IDs and the accepted GNU body-only
null policy unchanged.

## Concrete gap

The accepted NVC FST records `$timescale 1fs`: 5,000 ps is raw tick
5,000,000, and 15,000 ps is tick 15,000,000. Current waveform `Candidate`
records only `time_unit_ps_proofs: tuple[int, ...]`; treating each 1 fs raw
tick as 1 ps would be false. `src/observation_contract.py::_reason` cannot
accept a truthful unit proof for this capture. The accepted GHW and
Verilator readers both supply one integer-picosecond proof and must keep
their existing behavior. Can the selection contract check an **explicit
integer-femtosecond proof** by exact arithmetic while failing closed on
conflicting or malformed units?

## File ownership and pinned evidence

- Own only `src/observation_contract.py`, new
  `tests/test_m2_exact_fs_time_proof.py`, and new
  `docs/m2_exact_fs_time_proof_checkpoint.md`. Do not edit FST/GHW readers,
  provider, live adapter, `main.py`, existing tests/docs, ledger/checklist,
  source checkouts or external schemas. The supervisor reviews and updates
  the frozen ledger after integration.
- The supervisor has committed immutable
  `tests/fixtures/m2_parity_nvc_live.vcd` with this brief: 877 bytes,
  SHA-256
  `a9b48640aa7ade225f5132f5cc0e730957cd94d13032976f53b9f58ef6cbfd7b`.
  It is the accepted conversion of committed 498-byte
  `tests/fixtures/m2_parity_nvc_live.fst`, SHA-256
  `7f224614b67459ef52e18b42320362bb01c387c0a29e13cfaeb0010ceaa9f1ca`,
  from NVC live checkpoint `44f28fe`. The source/wrapper pins are
  `34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0`
  and `f6e9da8e0522937d504606e5273360d8b85b9ba11d5c7e6fee5608533fb15284`.
  Rehash the committed VCD and verify exactly one `1fs` timescale and the
  two raw checkpoint timestamps before using them as test inputs. No
  simulator or converter call is needed.

## Finite acceptance

1. Add one optional `time_unit_fs_proofs: tuple[int, ...] = ()` field at
   the **end** of `Candidate`, preserving current positional constructors
   and the existing `time_unit_ps_proofs` field. Treat this as an internal
   candidate field; do not change any product label or external schema.
   Existing GHW/FST readers continue to emit their current ps proofs and
   an empty fs proof by default.
2. For a waveform candidate, require exactly one proof family: either
   a tuple containing one positive plain-integer ps unit or a tuple
   containing one positive plain-integer fs unit. No proof gives
   `time_unit_absent`; both families, non-tuple values, multiple units,
   zero/negative units, booleans, floats or other malformed units give
   `time_unit_conflict`. Require `time_ticks` to be a plain nonnegative
   integer; missing, negative, boolean or noninteger ticks give
   `time_mismatch`. Then check equality using **integer arithmetic**:
   `ticks * unit_ps == request.time_ps` for legacy ps proof, or
   `ticks * unit_fs == request.time_ps * 1000` for fs proof. Off-grid or
   relabeled ticks give `time_mismatch`. Do not round a fractional ps.
   Preserve the existing exact path, source, index, ID, width, bit-mask
   and phase checks.
3. With the pinned NVC `1fs` times, a **synthetic** fixture-bound waveform
   candidate for raw ticks 5,000,000/15,000,000 and unit 1 fs may satisfy
   a `settled-at-timestamp` request at 5,000/15,000 ps, including the
   sentinel's `U` known mask. Reuse the fixture-specific provenance
   `Binding` from `tests/test_m2_nvc_binding_provenance.py` if practical,
   using the committed VCD directly to avoid a conversion. A waveform-only
   candidate must still be rejected for a `ReadOnly` request with
   `phase_mismatch`. This tests the **contract math**, not NVC decoding,
   actual waveform phase or general source binding.
4. Add pure negatives for no proof, both proof families, duplicate or
   malformed units, wrong raw tick, off-grid tick, negative/malformed
   tick, wrong requested time and falsely representing 1 fs as 1 ps.
   Verify legacy 1 ps GHW/Verilator examples and live candidates retain
   their previous selection/rejection outcomes. Run focused new and
   directly implicated contract/provider tests; expand only for a
   demonstrated regression. Record exact commands, counts and any
   internal serialization effect of the new optional field.
5. If the existing contract cannot gain this proof without weakening old
   checks, report the exact blocker rather than adding a permissive
   conversion or a general waveform parser. M2-OBS remains Open for NVC
   reader integration, alias/phase proof, general bindings, consumers and
   format choice.

## Resource budget

**Source-only, no simulator slot.** Use the committed 877-byte VCD and pure
unit tests; no NVC/GHDL/Verilator build, no FST conversion, no broad suite
or collection pass. Keep implementation to the contract file and two new
files above, with diff/syntax checks and the focused test modules.
