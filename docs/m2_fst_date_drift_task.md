# M2-OBS saved FST date-drift check

**Status:** prepared from accepted partial Inspector `028b245` under the
existing frozen `M2-OBS` row. This is a source-only saved-artifact check,
not a rerun or repair of the failed outer Verilator pytest, a waveform
`ReadOnly` phase proof, a default format choice, or a new gate. Preserve
the 21 IDs and accepted GNU body-only null policy.

## Concrete question

The bounded Verilator live-adapter run passed its Cocotb XML and six live
`ReadOnly` observations, but its outer pytest stopped when the 679-byte
FST differed from the older accepted byte pin. Supervisor review found
that the two converted VCD streams differ only in `$date`. Can a finite,
reproducible check prove this **exact saved pair** has byte-identical
declarations and events after removing only one complete header `$date`
block, while rejecting any other change and retaining both raw hashes?

## Owned files and fixed pins

- Own only new `tests/test_m2_fst_date_drift.py` and
  `docs/m2_fst_date_drift_checkpoint.md`. The supervisor has already
  committed the actual 679-byte new capture as
  `tests/fixtures/m2_verilator_adapter_date.fst`; the older accepted
  capture is `tests/fixtures/m2_parity_verilator.fst`. Do not edit either
  binary, the failed `tests/test_m2_verilator_live_adapter.py`, production
  reader/provider/contract, ledger/checklist, source checkouts or external
  schemas. The supervisor updates the frozen ledger after review.
- Old FST SHA-256 is
  `150f3c945a6b3bcaeecdba1bd842ec31956128e2f683cd07f9ce30981977e308`;
  new FST SHA-256 is
  `aee93b8170b9385775831145917a12fa4a3263cbb8351386055129025192dff7`.
  Both are 679 bytes. `/usr/bin/fst2vcd` SHA-256 is
  `727e1d46c9e0163a2e9fe393dfaab5b73f13915d98d433ffbfc3456ba678c622`.
  Old converted VCD is 1,077 bytes, SHA-256
  `0e8a436ffba406b279978ebd20380c2cc3cd6a825d91f117cc99c33bb8b28680`;
  new converted VCD is 1,077 bytes, SHA-256
  `32456b93a0920e6f27cd0f6f8f5c9a3dc54d5f3fc2cc8697f2ac740624a022b2`.
  Removing only the complete `$date` block yields SHA-256
  `63deda200c5e81a79e1676d475b33b95430184c38dd3a3ace0d4eaddd4dbce12`
  for each stream. The saved new-run report SHA-256 is
  `b26315617a5b970ad2afe146f73bc4f064b8331343821425231d23435d959782`;
  its XML passed one Cocotb case, but the outer pytest failed at the raw
  FST assertion. See `docs/m2_verilator_live_adapter_checkpoint.md`.

## Finite acceptance

1. Rehash both committed FST files and the converter before bounded
   conversion. Bound converter runtime to five seconds and stdout to
   16 KiB, and require successful exit plus both exact raw VCD hashes.
   A missing/different tool or changed FST must fail closed; do not fetch
   a replacement artifact from `/tmp` or rerun the simulator.
2. For diagnosis only, remove exactly one complete `$date ... $end`
   block at the start of the VCD header. Require a closed block before
   `$version` and `$timescale`, valid ASCII and no second `$date` block.
   Preserve every other byte, including whitespace, declarations,
   identifiers, timescale, timestamps and events. Assert the canonical
   digest above and byte-for-byte equality of the remaining streams.
   Do not add this transformation to the production FST reader.
3. With the **separate raw new FST and VCD hashes** as reader pins,
   re-read `internal_word`, `words[0]`, and `words[1]` at 5,000/15,000 ps
   through the existing bounded FST reader and the source/instance binding
   fixture at `9e1cb22`. All six settled values must match `00/00/55`
   and `A3/A3/5C`, with exact path/ID/index and all-known masks.
   A `ReadOnly` request supplied only these settled candidates must remain
   unresolved with `phase_mismatch`. This is a saved-trace check; it does
   not change the failed outer pytest's result.
4. In-memory negative VCD controls must reject missing, duplicate,
   malformed or moved `$date` blocks and a change outside that block,
   including at least one changed signal event, timestamp, path or ID,
   and timescale. A date-only change may preserve the canonical digest;
   every other mutation must fail. Document exact commands, hashes,
   outcomes and limits without calling this waveform `ReadOnly` parity.

## Resource budget and remaining dependency

**Source-only:** the two committed 679-byte FSTs, pinned bounded
`fst2vcd` calls, six saved-trace reader selections and small in-memory
negative controls. No simulator setup/run or exclusive slot, broad pytest,
real core or 202-key collection. Wrapper may use the free simulator slot
independently. `M2-OBS` remains Open for general source bindings, alias and
phase proof, unknown FST behavior, NVC, module consumers and measured
format selection. A later phase/default decision must use its own bounded
evidence and must not infer success from this metadata-only comparison.
