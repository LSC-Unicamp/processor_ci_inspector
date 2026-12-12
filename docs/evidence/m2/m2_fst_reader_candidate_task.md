# M2-OBS bounded FST reader candidate

**Status:** prepared under frozen `M2-OBS` from clean Inspector `b9e23f3`
or a clean descendant. This is the first bounded decoder-to-contract slice,
not a default format, a complete observation reader, a new gate, or an M3
entry. The fixed 21 IDs, accepted HDL/License gates and GNU body-only null
policy stay unchanged.

## Concrete question

The accepted Verilator checkpoint `9f5bbb2` proved six internal live/FST
settled-value matches, and the accepted fallback contract
`796f159`/`b9e23f3` can select a waveform candidate only after the caller
supplies verified source, path, index, width, time and phase. Its current
tests supply those candidate facts by hand. Can a **bounded FST adapter**
verify the facts that actually occur in the converted trace and produce a
`settled-at-timestamp` candidate for that contract, while refusing an
ambiguous or unsupported trace? The adapter cannot prove a `ReadOnly` or
delta phase, source aliases, or unknown-state support from this two-state
fixture.

## Exact ownership and pinned inputs

- Own only new `src/fst_observation_reader.py`,
  `tests/test_fst_observation_reader.py`,
  `tests/fixtures/m2_parity_verilator.fst` (679 bytes copied byte-for-byte
  from the accepted saved FST), and `docs/m2_fst_reader_checkpoint.md`.
  Do not edit `observation_contract.py`, `main.py`, existing M2 tests/docs,
  ledger/checklist, source checkouts, or external contracts. Do not wire
  GPR/interface/Datapath/Forwarding/ISA consumers yet.
- Source fixture: `SV_CORE` in `tests/test_m2_cross_format_parity.py`,
  SHA-256 `c5ae5537ca8eebc339b1058ccc6719a87efe3c02a5c64b3d386e3b2fbd510baf`.
  The captured FST SHA-256 is
  `150f3c945a6b3bcaeecdba1bd842ec31956128e2f683cd07f9ce30981977e308`;
  the accepted `/usr/bin/fst2vcd` conversion produced 1,077 VCD bytes with
  SHA-256 `0e8a436ffba406b279978ebd20380c2cc3cd6a825d91f117cc99c33bb8b28680`.
  On this host `/usr/bin/fst2vcd` has SHA-256
  `727e1d46c9e0163a2e9fe393dfaab5b73f13915d98d433ffbfc3456ba678c622`;
  it has no reliable version string. Treat a missing or different tool as an
  explicit unsupported dependency for the pinned integration check, not a
  reason to silently switch converters.

## Finite acceptance

- The adapter takes an explicit `Request` and source-verified `Binding`
  from `src/observation_contract.py`, an actual source file, an FST file,
  and expected source/FST hashes. It re-hashes the file bytes before
  conversion. The explicit binding may map Cocotb's
  `processorci_top.u_core.words[0]` to VCD's
  `processorci_top.u_core.words.words[0]`; the reader must verify the exact
  VCD declaration and identifier for that mapping. It must not derive an
  alias from equal values or similar names. State clearly that the
  source-to-logical binding itself remains caller-verified.
- Invoke only pinned `fst2vcd` with a finite timeout and bounded input and
  output sizes. Validate one physical `$timescale 1ps`, complete scopes,
  unique exact declaration for the requested observed path, width 8 and
  `[7:0]` for the three reviewed vectors, and the binding's exact VCD
  identifier. For `words[0..1]`, validate index against the explicit
  binding and the pinned source's `[0:1]` declaration; the exact source hash
  proves that declaration for this fixture, so do not add a general HDL
  parser. Return a `Candidate` with source
  `waveform`, actual path/ID, raw tick and `time_ps`, and phase
  `settled-at-timestamp` only. Mark phase verified only for that restricted
  settled interpretation when the event stream is unambiguous; never mark
  `ReadOnly` verified from this conversion.
- For the committed FST, run the adapter on `internal_word` and both array
  elements at 5,000 and 15,000 ps. Pass each candidate into
  `select_observation`; all six settled results must match the reviewed
  values `00/00/55` and `A3/A3/5C`, with known mask `11111111`.
  `ReadOnly` requests using only these waveform candidates must remain
  unresolved. Record conversion argv, sizes and hashes in the checkpoint.
- Pure negative fixtures must reject wrong source or FST hash, missing or
  conflicting timescale, missing/duplicate path or identifier, wrong width
  or array index, missing value before the requested time, invalid bits,
  malformed/truncated conversion output, and **multiple events for the
  selected identifier at one timestamp** when delta order is unproved.
  A failed converter or size/timeout limit returns a reasoned unresolved
  result, never a fabricated zero or stale value. Keep parser errors
  distinguishable from missing visibility. No synthetic negative may be
  reported as a real observed backend defect.
- Add focused tests and documentation with exact commands, hashes,
  reviewed positive/negative outcomes and limits. The parser may support
  only the measured small VCD subset and fail closed elsewhere. It may not
  claim FST `X/Z/U` behavior, phase equivalence, general alias identity,
  GHW/NVC support, consumer wiring, or a default format. `M2-OBS` stays
  Open under the existing denominator.

## Resource budget

**Source-only:** no simulator compile/run and no exclusive simulator slot.
Use one committed FST fixture and read-only conversion, plus small in-memory
negative VCD strings. Run focused tests and diff/syntax checks only; no
broad pytest or 202-key collection. Wrapper currently owns the shared
simulator slot with ctx_b15b5af2c0a2 and is unaffected. If the installed
reader cannot satisfy this finite subset safely, record the first exact
blocker rather than adding a broad custom waveform engine.
