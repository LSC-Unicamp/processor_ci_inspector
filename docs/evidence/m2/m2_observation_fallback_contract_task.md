# M2-OBS source and phase fallback contract

**Status:** prepared under the frozen `M2-OBS` row from clean Inspector
`b00e294` or a clean descendant. This is a bounded production contract
slice, not a new gate, format choice, waveform decoder, or M3 entry. The
21 gate IDs, accepted HDL rows, and GNU body-only null policy stay fixed.

## Concrete question

The accepted GHDL and Verilator live checkpoints `894ada8` and `9f5bbb2`
show exact internal values at two `ReadOnly` points, while their same-run
GHW/FST readers supply only settled-at-timestamp values. The GHW phase
audit `5765eba` observed a live same-timestamp `0 -> 1 -> 0` transient
that installed `ghwdump` did not expose. FST's two-state fixture exercises
only all-known masks, and equal wrapper/core values do not prove aliases.

Can one small, producer-neutral observation contract **fail closed** when a
requested sampling phase, source path/index/width, time unit, or unknown
mask is unproved, using a verified live observation as the bounded fallback
when available? This should establish the selection rule that later FST/GHW
readers and module consumers can call. It does not assert that an existing
reader can recover delta order or that all signals have live handles.

## Exact ownership and evidence pins

- Own only new `src/observation_contract.py`,
  `tests/test_observation_contract.py`, and
  `docs/m2_observation_fallback_checkpoint.md`. Do not edit `main.py`,
  Makefile routing, existing readers/tests, ledger/checklist, source
  checkouts, or external contracts. Do not wire this into GPR/interface or
  other module algorithms yet.
- Use the accepted saved evidence as case inputs, with these source and
  trace pins: SystemVerilog core
  `c5ae5537ca8eebc339b1058ccc6719a87efe3c02a5c64b3d386e3b2fbd510baf`,
  Verilator FST `150f3c945a6b3bcaeecdba1bd842ec31956128e2f683cd07f9ce30981977e308`;
  VHDL core
  `34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0`,
  GHDL GHW `de5e1f1ab1fb901080288b4822ccc0eac97b43312861045d95dc531e19319427`.
  The focused tests can embed the small reviewed records from the checkpoint
  JSON, including live path/index/width and waveform path/element IDs;
  they must cite these pins. Do not depend on disposable `/tmp` paths for
  the normal focused test.

## Finite acceptance

- Define a small request/result model for one signal at `time_ps` and a
  requested phase, with bit string, derived known mask, selected source
  (`live`, `waveform`, or `unresolved`), visibility status, exact source
  digest, logical and observed hierarchical paths, array index if any, and
  width. An explicit source-verified binding maps the logical signal to each
  backend path; for example FST's `u_core.words.words[0]` scope differs from
  Cocotb's `u_core.words[0]` handle. Do not infer that binding from equal
  values or a similar name.
  Accept the reviewed logic alphabet `0/1/U/X/Z/W/L/H/-`; derive mask `1`
  only for `0/1`, preserving every other state as unknown rather than
  coercing it to zero. Keep rejected candidate reasons accessible to the
  caller.
- A waveform candidate may serve a **settled-at-timestamp** request only
  with one verified physical time unit, matching time/source digest/path,
  an approved path binding, exact width/index identity, and valid bits. A
  `ReadOnly` request cannot
  be satisfied by the current FST/VCD or GHW/ghwdump settled value merely
  because the bits match. It selects a verified same-phase live value or
  returns explicit unresolved. A live candidate also needs matching
  source/path binding/index/width/time and visibility; no handle means
  unresolved.
- If a waveform and live candidate both claim the requested phase and
  disagree on bits, return a conflict/unresolved result rather than
  silently preferring one. Equal values at two distinct paths do not create
  an alias. Ambiguous element IDs, absent/conflicting GHW time resolution,
  malformed width, missing handle, and unsupported phase must each have a
  distinct tested fail-closed outcome.
- Focused tests must cover the accepted 5,000/15,000 ps FST and GHW values,
  the GHW `UUUUUUUU` sentinel and `00000000` known mask, a synthetic
  same-timestamp delta request that **does not** fall back to a settled
  waveform, and negative source/path/index/time/width/alias cases. Include
  at least one test where the waveform and live bits happen to match but
  identity fails. These are contract tests; do not claim full reader or
  phase parity from them.
- Document the selected cases, rejection reasons, exact focused command,
  result, and the remaining reader/format/transition limits. No production
  decoder or default format choice is authorized by this brief. Keep
  `M2-OBS` Open for indexed transitions, real FST/GHW decoder integration,
  alias/source mapping, phase proof, NVC native format, and measured format
  selection.

## Resource budget

**Source-only:** no simulator compile/run and no exclusive simulator slot.
Run only the focused contract tests and diff/syntax checks; no broad pytest
or 202-key collection. Wrapper's current GHDL simulator slot is unaffected.
If the contract needs an external shared-schema change, stop at a precise
dependency report rather than editing the neutral package privately.
