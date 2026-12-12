# M2-OBS source-only binding admission slice

**Base:** clean Inspector `5688fb1`. This assignment is an increment under the
existing open `M2-OBS` row of the frozen 21-gate ledger. Wrapper owns the shared
simulator slot. No simulator, trace conversion, collection pass, production
default, License change, ledger edit, or checklist edit is authorized here.

## Question and boundary

`Binding(source_verified=True)` is currently supplied by a caller. Add a
small, pure admission function that issues a `Binding` only after a caller
provides independently attributed source, live-handle, and trace-declaration
identity evidence. It must keep phase and alias questions explicit: equal bits,
equal names, or a shared trace ID cannot establish provenance. It is an
evidence validator, not an HDL parser, automatic mapper, capture runner,
waveform `ReadOnly` proof, or production consumer switch.

The accepted fixture-specific examples are
`docs/m2_binding_provenance_checkpoint.md`,
`docs/m2_nvc_binding_provenance_checkpoint.md`, and
`docs/m2_ibex_live_fst_binding_checkpoint.md`. Inspect their attributed
excerpts and `src/observation_contract.py`, `src/observation_provider.py`,
`src/live_observation_reader.py`. Do not make one fixture's naming rule a
universal alias rule. The Ibex source/config/wrapper and capture pins in the
last checkpoint are the real-core control; a changed pin leaves it unresolved.

## Child ownership

Work in a new child worktree based on `5688fb1`. Own only new
`src/observation_binding_admission.py`,
`tests/test_m2_binding_admission.py`, and
`docs/m2_binding_admission_checkpoint.md`. Do not edit existing production
modules, readers, fixtures, tests, docs, ledger, checklist, external checkouts,
or this assignment. Commit the result in the child branch and report its full
SHA, exact changed files and focused command/result. The High supervisor owns
independent review and serial ledger/checklist integration.

## Finite acceptance

- Define explicit immutable evidence types for source selection (logical
  signal, source digest, instance/port association, index and width), live
  path (source/run attribution, path, index and width), and trace declaration
  (same capture attribution, format, path, selected ID tuple, index and width).
  Require exact nonempty SHA-256 pins for the underlying source and capture
  artifacts; require a caller-provided statement of reviewed source and
  declaration identity rather than deriving it from equal values.
- Admit only a unique, exact, source-bound mapping for one requested element.
  Validate both observed paths and selected trace IDs, width/index, capture
  format and source/run identity. Refuse missing, stale, conflicting, duplicate,
  or ambiguous evidence. Return a typed unresolved reason and no verified
  binding on failure. No fallback to a same-named path or equal bits.
- Produce the existing `Binding` only on success, with
  `source_verified=True`; preserve the established live and waveform path
  distinction and ordered waveform element IDs. Keep `ReadOnly` live and
  `settled-at-timestamp` waveform phases separate. The new function must not
  assert waveform phase equivalence or infer physical alias identity.
- Prove with pure tests one accepted pinned parity mapping and, if all
  committed attribution needed is present, the pinned Ibex mapping. If the
  Ibex committed excerpt lacks an independent proof field, record that exact
  limitation and keep the case unresolved. Cover changed source/wrapper/run/
  trace pins, wrong instance or port, swapped array index, width/path/ID
  mismatch, duplicate ID, absent reviewed identity, and same-value decoys.
  Do not treat handcrafted metadata alone as a real-core proof.
- The checkpoint must give exact files and SHA-256s used, the finite focused
  test result, accepted and rejected cases, and remaining general source,
  alias, phase, consumer, cross-format and format-selection limits. Leave
  `M2-OBS` Open.

## Budget and stop rule

Use committed source/excerpts and bounded in-memory tests. Run at most two
focused pytest commands totaling at most 90 seconds; no installed frontend,
`fst2vcd`, `ghwdump`, build, Cocotb run or broad collection. If the committed
attribution cannot justify an accepted real-core binding, report the partial
result and missing field without widening the work. Fail closed on uncertain
identity or backend aliases.
