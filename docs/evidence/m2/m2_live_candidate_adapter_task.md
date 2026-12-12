# M2-OBS bounded live candidate adapter

**Status:** prepared from accepted Inspector `7b64022` under the existing
frozen `M2-OBS` row. This is the next measured live-observation slice, not a
new gate, a general generated-wrapper binding rule, a default format, or M3
work. Preserve 21 gate IDs and the accepted GNU body-only null policy.

## Concrete question

`src/observation_provider.py` can fall back to a live `Candidate`, but its
focused tests create that candidate from saved records. Can a small Cocotb
adapter create an exact-path/index/width/time `ReadOnly` candidate from a
real visible handle, preserving unknown bits and returning an explicit
reason when the handle or phase proof is absent? The accepted GHDL fixture
already observed the required paths at two checkpoints; one current run
must verify the adapter itself before treating it as a production candidate.

## Ownership and pinned setup

- Own only new `src/live_observation_reader.py`,
  `tests/test_m2_live_candidate_adapter.py`, and
  `docs/m2_live_candidate_checkpoint.md`. Do not edit existing readers,
  provider, contract, `main.py`, Makefile routing, module consumers,
  ledger/checklist, source checkouts or external contracts. The supervisor
  updates the frozen ledger after review.
- Use `VHDL_CORE` and `VHDL_WRAPPER` from
  `tests/test_m2_cross_format_parity.py`: SHA-256
  `34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0`
  and `f6e9da8e0522937d504606e5273360d8b85b9ba11d5c7e6fee5608533fb15284`.
  The existing GHDL 6.0.0/Cocotb 2.1.0 checkpoint is `894ada8`;
  source/config/wrapper pins and 5,000/15,000 ps `ReadOnly` observations
  are in `docs/m2_ghdl_live_visibility_checkpoint.md`. The committed
  803-byte GHW is SHA-256
  `de5e1f1ab1fb901080288b4822ccc0eac97b43312861045d95dc531e19319427`.
  Use the pinned Cocotb 2.1 environment `/tmp/hdl4b-cocotb-2.1` if still
  present; record actual tool versions and effective GHDL argv in the new
  result. Stop at an explicit dependency if those pins are unavailable.
- Derive the fixture `Binding` inputs on the host through the accepted
  source/instance/live/trace provenance check at `9e1cb22` and pass only
  those reviewed fields into Cocotb. Do not infer mappings from equal
  values, matching suffixes or shared GHW port IDs. A caller-supplied
  `source_verified=True` remains an assertion for arbitrary cores.

## Finite acceptance

1. Provide one bounded async batch operation that awaits Cocotb `ReadOnly()`
   once and then reads one or more requested handles at that same phase.
   Require each `Request` to have
   `phase="ReadOnly"`, a reviewed `Binding`, and the exact requested
   physical time. Resolve the recorded dotted live path from `dut`, with
   explicit indexed-array handling; verify the handle's actual `_path`,
   array bounds/index, declared width, bit-string length and allowed
   `0/1/U/X/Z/W/L/H/-` alphabet. Mark `phase_verified=True` only after the
   trigger and exact time check. Return a `Candidate` or a distinct reason
   per request,
   never a zero/default bit string. Do not fall back to an unverified path
   attribute or a guessed index.
2. Use one pinned GHDL setup and **one short Cocotb run** with reset-isolated
   5,000 and 15,000 ps checkpoints. Capture `internal_word`, `words[0]`,
   `words[1]` and the unassigned `sentinel` through the adapter. Assert
   the same-run values `00/00/55/U` and `A3/A3/5C/U`, exact live paths,
   widths and index range. `sentinel` must remain `UUUUUUUU` and produce
   known mask `00000000` through `select_observation`. Record Cocotb XML,
   source/config/wrapper hashes, effective argv, run log and a compact
   candidate trace. Test that this live candidate satisfies a `ReadOnly`
   request, while a same-time settled GHW candidate alone still cannot.
3. Add focused pure negative tests for wrong source digest or unverified
   binding, absent or wrong handle/path, wrong array range/index, width
   mismatch, invalid bits, value-read error, wrong requested time and
   unsupported phase. A missing handle must be distinguishable from a
   malformed value. Neither reader errors nor selection rejections may be
   overwritten by the live adapter. Verify that no failure sets
   `phase_verified=True` or supplies a fabricated value.
4. Document the exact command, pins, observed phase and limits. The adapter
   proves only this GHDL fixture's live `ReadOnly` capture and bounded
   structural checks. It does not prove waveform delta equivalence,
   general source-to-handle mapping or aliases, NVC, Verilator live
   behavior, transition queries, module consumer wiring, or a default
   trace format. `M2-OBS` stays Open.

## Resource budget and dependency

This task **needs the exclusive simulator slot**: at most one GHDL
analysis/elaboration and one short Cocotb run, plus focused pure tests,
syntax/diff checks and saved-artifact review. No broad pytest, real-core
build or collection pass. Wrapper currently reserves the shared slot for
its SV AXI reset check; dispatch the simulator task only after Wrapper
reviews and releases that slot. If the existing fixture cannot expose a
required handle or exact time under the pinned tools, report the first
failure and stop rather than broadening to another core or format.
