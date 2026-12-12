# M2-OBS native NVC live internal visibility check

**Status:** prepared from accepted Inspector `1821433` under the frozen
`M2-OBS` row. This is one backend visibility checkpoint, not a new gate,
general source binding, NVC FST reader, waveform phase proof, or default
format. Keep 21 gate IDs and the accepted GNU body-only null policy fixed.

## Concrete question

The accepted NVC/Cocotb run `c32387e` asserted only top ports at `ReadOnly`.
Its 492-byte FST shows `u_core.internal_word`, two indexed `words` elements,
and an unassigned `sentinel`; the saved-reader boundary `95b19aa` shows the
current bounded FST reader cannot decode that NVC representation. Can the
same pinned native NVC fixture expose those **internal handles live** through
Cocotb at 5,000 and 15,000 ps `ReadOnly`? A waveform declaration does not
establish live visibility. This check measures the actual NVC path, index,
width, value and error for each handle; it does not infer an alias from equal
values or assert waveform `ReadOnly` equivalence.

## Exact ownership and pinned setup

- Own only new `tests/test_m2_nvc_live_visibility.py` and
  `docs/m2_nvc_live_visibility_checkpoint.md`. Use a disposable scratch
  directory and an opt-in test. Do not edit production readers, contract,
  provider, live adapter, Makefile routing, existing M2 fixtures/tests/docs,
  ledger/checklist, core files or external schemas. The supervisor updates
  the frozen ledger after review.
- Reuse `VHDL_CORE` and `VHDL_WRAPPER` from
  `tests/test_m2_cross_format_parity.py` unchanged, SHA-256
  `34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0`
  and `f6e9da8e0522937d504606e5273360d8b85b9ba11d5c7e6fee5608533fb15284`.
  Recreate the neutral `parity.json` with accepted SHA-256
  `8f5ac0230bcca793d2b7994a1f2220bc762e1006178cb930ded0c6864d2e154a`.
  Use `/usr/bin/nvc` 1.23.1, SHA-256
  `d3aa823ab66419f6a962c51a4a06f9e061f4800db104ff479ccd6d38e2567ea0`,
  and Cocotb 2.1.0 in `/tmp/hdl4b-cocotb-2.1`. Check these pins before
  any build. Stop with an explicit dependency if they changed.
- Use the generated neutral NVC Makefile with the exact single argument
  `SIM_ARGS=--format=fst --wave=trace.fst --dump-arrays=2`, as in the
  accepted NVC run. Record effective ordered analysis, elaboration, `-r`,
  VHPI load and trace flags, plus Makefile, Cocotb case, log, XML, source,
  config and raw FST hashes. The new raw FST may have a different date/hash;
  pin its **actual** bytes and never substitute the prior 492-byte capture.

## Finite acceptance or precise limitation

1. Drive the accepted reset/clock/data sequence: at 5,000 ps reset rising
   edge, and at 15,000 ps free rising edge with `data_in=0xA3`. Assert top
   ports at each `ReadOnly` checkpoint, including actual time. Expected
   source-defined internal known bits are `00/00/55` at 5,000 ps and
   `A3/A3/5C` at 15,000 ps for `internal_word`, `words(0)` and `words(1)`.
   The unassigned VHDL `sentinel` should be eight `U` bits if visible.
2. At each checkpoint, enumerate `u_core` and the four requested internal
   handles through NVC's actual Cocotb hierarchy. Record actual `_path`,
   array bounds/index, width and `str(value)`; classify each as visible
   with exact bits, missing/unexposed, ambiguous index/width, or read error.
   A missing handle is a visibility limit, never zero. Fail a focused test
   if a visible known value conflicts with the pinned source oracle or an
   accessible sentinel is silently converted to known zero. Do not add a
   flattened output or change RTL to make a handle visible.
3. If an internal path/index/width is independently tied to the pinned
   source and `u_core` instance, exercise the existing
   `src/live_observation_reader.py` only for that exact fixture binding and
   record its `ReadOnly` candidate or explicit rejection. If the observed
   NVC handle shape cannot meet that adapter's checks, record the exact
   reason without changing the adapter. A caller-supplied
   `source_verified=True` is not a general binding proof.
4. Keep the same-run FST as a bounded trace control. Require it to be
   nonempty and at most 8 MB; pin its actual SHA-256. At most one conversion
   with the pinned `/usr/bin/fst2vcd` (SHA-256
   `727e1d46c9e0163a2e9fe393dfaab5b73f13915d98d433ffbfc3456ba678c622`),
   five-second timeout and 8 MB output cap may inventory corresponding
   VCD declarations and settled bits. Compare only exact verified
   source/path/index/width identities. Equal stable bits are not proof of
   delta or `ReadOnly` waveform phase; shared input IDs remain ambiguous.
5. Save the run command, duration, XML outcome, frontend argv, source and
   artifact hashes, live classifications and any same-run settled trace
   comparison. Add small pure negatives for missing path, wrong width/index
   and absent `ReadOnly` phase proof where the existing live adapter accepts
   fixture inputs. No simulator retry, alternate backend or broad test run
   to pursue an absent handle. `M2-OBS` stays Open for general bindings,
   reader/alias/phase semantics, consumers and format choice.

## Resource budget and dependency

**One exclusive simulator slot:** at most one native NVC analysis/elaboration
and one short Cocotb run, with a 90-second outer timeout and at most one
bounded conversion of its same-run FST. Focused opt-in and pure tests plus
diff/syntax checks only. No GHDL/Verilator run, real processor, broad suite
or collection pass. Coordinator must confirm Wrapper has released the slot
before dispatch; the slot was reported free after its VHDL check
`119806a`/`fb9a53c`, but that status may change.
