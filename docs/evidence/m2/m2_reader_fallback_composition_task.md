# M2-OBS bounded reader and live-fallback composition

**Status:** prepared from accepted Inspector `aa139fc` under the existing
frozen `M2-OBS` row. This slice composes the two bounded waveform readers
with the source/phase selection contract. It does not select a default
waveform format, prove general binding or alias identity, wire a module
algorithm, or enter M3. Keep the fixed 21 IDs and accepted GNU-null policy.

## Concrete question

`fst_observation_reader.py` and `ghw_observation_reader.py` each return a
verified `settled-at-timestamp` candidate or a reason. The contract in
`observation_contract.py` selects exact-phase evidence and can fall back to
live Cocotb. Today focused tests call each reader and selector separately.
Can one small, explicit composition path carry a reader failure, a verified
live candidate and the final unresolved/selected result without silently
upgrading a settled waveform to `ReadOnly` or fabricating a value?

## Exact ownership and pinned evidence

- Own only new `src/observation_provider.py`,
  `tests/test_observation_provider.py`, and
  `docs/m2_reader_fallback_composition_checkpoint.md`. Do not edit the
  existing readers, contract, `main.py`, Makefile generation, module
  algorithms, source checkouts, ledger/checklist or external schemas. The
  supervisor reviews and updates the frozen ledger separately.
- Use the committed parity fixture sources and traces. SystemVerilog core
  SHA-256 `c5ae5537ca8eebc339b1058ccc6719a87efe3c02a5c64b3d386e3b2fbd510baf`,
  FST SHA-256 `150f3c945a6b3bcaeecdba1bd842ec31956128e2f683cd07f9ce30981977e308`,
  converted VCD SHA-256 `0e8a436ffba406b279978ebd20380c2cc3cd6a825d91f117cc99c33bb8b28680`.
  VHDL core SHA-256 `34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0`,
  GHW SHA-256 `de5e1f1ab1fb901080288b4822ccc0eac97b43312861045d95dc531e19319427`,
  hierarchy output SHA-256
  `2896055913ab5fa17a7fc5c76701343827892f56814056b6497f96d4e4f642bf`,
  timed output SHA-256
  `5caa587de1b3d873aa02d160bde8de46b858ed64e4cacbb36211052f172825a1`.
  GHDL physical time comes only from the captured `ghdl -r
  --time-resolution=ps --wave=trace.ghw` argv in
  `docs/m2_ghw_reader_checkpoint.md`.
- Obtain test `Binding`s through the finite source/instance/live/trace
  provenance check in `tests/test_m2_binding_provenance.py` and its
  attributed excerpt, rather than setting `source_verified=True` on an
  invented mapping. Load that test helper by its file path if needed;
  importing `tests` by package name can resolve to installed site-packages.
  This is proof for those fixture paths only. The
  provider may accept a caller-supplied `Binding`, but it must reject
  `source_verified=False`; its API/docs must state that an arbitrary
  caller's `True` is not independent proof and is not yet suitable for
  general production consumers.

## Finite acceptance

1. Require an explicit capture type (`fst`, `ghw`, or none) and complete
   format-specific file/pin inputs. Dispatch only to its matching bounded
   reader; unsupported/mismatched format and missing metadata return a
   reasoned unresolved result. Do not infer a format from a file suffix,
   frontend name, source language or available converter. Keep the reader
   reason alongside the selection contract's rejected-candidate reasons.
2. At 5,000 and 15,000 ps, use real reader calls for at least one internal
   8-bit vector and both indexed `words` elements per frontend, plus the
   GHW `U` sentinel. For `settled-at-timestamp`, exact waveform candidates
   select with reviewed values/masks. For `ReadOnly`, those same waveform
   candidates alone remain unresolved; a separately supplied, phase-verified
   live candidate at the same source/path/index/width/time can be selected.
   The source of that live candidate and its limited proof must be recorded.
3. Test a missing live handle, live/waveform value conflict for the same
   claimed phase, wrong live path or index, wrong source digest, wrong trace
   pin, absent GHDL time resolution, malformed reader output, missing
   capture, and unknown format. Preserve distinct `reader` and `contract`
   failure reasons. No failure may become zero, an empty bit string, or a
   successful fallback lacking phase proof.
4. Do not claim that the saved waveform represents Cocotb's `ReadOnly`
   delta or that equal values/port IDs prove aliases. Do not wire GPR,
   interface, Datapath, Forwarding or ISA consumers. State that general
   generated-wrapper mapping, NVC decoding, cross-format unknown behavior,
   transition queries, measured default/cost, and a production live
   capture adapter remain open under `M2-OBS`.

## Resource budget and dependency

**Source-only:** focused provider, reader and contract tests with the
existing tiny committed FST/GHW fixtures and bounded converters; no
simulator setup/run, exclusive slot, broad pytest or 202-key collection.
Wrapper currently owns the simulator slot for its SV AXI error-response
check; this assignment can run concurrently. The general consumer path
depends on a source-verified binding mechanism beyond the pinned parity
fixtures and a production live-candidate adapter; report those as explicit
follow-up dependencies, not implied acceptance from this composition.
