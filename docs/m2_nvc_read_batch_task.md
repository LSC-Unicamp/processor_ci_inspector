# M2-OBS native NVC public `read_batch` phase check

**Status:** prepared from accepted Inspector `d7b9c3e` under the frozen
`M2-OBS` row. This is one fixture-specific live adapter checkpoint, not a
general source binding rule, waveform `ReadOnly` proof, NVC FST reader,
consumer integration, format choice, or new gate. Preserve 21 IDs and the
accepted GNU body-only null policy.

## Concrete question

The accepted NVC run `44f28fe` found four internal handles after an external
Cocotb `ReadOnly()` call, but invoked the private `_sample` function directly.
The source-only review `f3d5ecb` now pins the four fixture bindings from the
VHDL source, `u_core` instance, attributed live paths and same-run VCD IDs.
Can the **public** `src/live_observation_reader.py::read_batch` await its own
`ReadOnly()` trigger under native NVC 1.23.1/Cocotb 2.1.0 and return exact
phase-verified live candidates for those four bindings at 5,000 and
15,000 ps? A passing run proves only this fixture/backend path. It cannot
make timestamp-only FST values equivalent to Cocotb `ReadOnly`.

## File ownership and pins

- Own only new `tests/test_m2_nvc_read_batch.py` and
  `docs/m2_nvc_read_batch_checkpoint.md`. Do not edit production readers,
  contract, provider, Makefile routing, existing M2 tests/fixtures/docs,
  ledger/checklist, source checkouts or external schemas. Use a disposable
  scratch directory and an opt-in focused test. The supervisor will update
  the frozen ledger after review.
- Reuse exact `VHDL_CORE` and `VHDL_WRAPPER` bytes from
  `tests/test_m2_cross_format_parity.py`, SHA-256
  `34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0`
  and `f6e9da8e0522937d504606e5273360d8b85b9ba11d5c7e6fee5608533fb15284`.
  The neutral config SHA-256 is
  `8f5ac0230bcca793d2b7994a1f2220bc762e1006178cb930ded0c6864d2e154a`.
  Use `/usr/bin/nvc` 1.23.1, SHA-256
  `d3aa823ab66419f6a962c51a4a06f9e061f4800db104ff479ccd6d38e2567ea0`,
  with Cocotb 2.1.0 from `/tmp/hdl4b-cocotb-2.1`. Verify these pins before
  building; stop on a changed dependency.
- Derive each `Binding` from accepted
  `tests/test_m2_nvc_binding_provenance.py` using its committed 2,502-byte
  excerpt and 498-byte FST. The excerpt and FST SHA-256 values are
  `1a6480e75c4445e38f0fba01e9a89b0c5fb59e5187d012ff5440dfc2a184bdc3`
  and `7f224614b67459ef52e18b42320362bb01c387c0a29e13cfaeb0010ceaa9f1ca`.
  If the host provenance check needs VCD declarations, allow **at most one**
  bounded conversion of that committed FST using `/usr/bin/fst2vcd` SHA-256
  `727e1d46c9e0163a2e9fe393dfaab5b73f13915d98d433ffbfc3456ba678c622`;
  require the accepted 877-byte VCD SHA-256
  `a9b48640aa7ade225f5132f5cc0e730957cd94d13032976f53b9f58ef6cbfd7b`.
  Do not invent a mapping from matching live and waveform values.

## Finite acceptance or precise failure

1. Generate the normal neutral NVC Makefile from the pinned fixture and
   use the same single make argument
   `SIM_ARGS=--format=fst --wave=trace.fst --dump-arrays=2` as the accepted
   NVC runs. Record exact source and wrapper analysis order, elaboration,
   `-r`, VHPI load and forwarded flags in effective argv. The new trace may
   have different date bytes; pin its actual SHA-256 and size without
   asserting equality to an earlier capture. No conversion of this new
   trace is required.
2. At a reset rising edge at 5,000 ps and free rising edge at 15,000 ps
   with `data_in=0xA3`, call **`await read_batch(dut, items)`** once per
   checkpoint, with all four source-proved fixture `LiveRead` items. Do not
   call `_sample` or an external `ReadOnly()` trigger in the positive path.
   Assert all returned candidates have no reason, `phase="ReadOnly"`,
   `phase_verified=True`, exact physical time, live path, index, width eight
   and bits `00/00/55/U` then `A3/A3/5C/U`. Check actual array range
   `[0, 1]`. Assert the wrapper top ports separately at the checkpoint.
3. Pass each candidate through `select_observation` with its exact request
   and binding. Require the live source to be selected and the sentinel's
   `UUUUUUUU` to yield known mask `00000000`; known vectors must have
   all-one known masks. Check that a settled-only waveform candidate cannot
   satisfy the same `ReadOnly` request. This is a contract distinction,
   not a claim about waveform delta timing.
4. Add small pure controls for failed/absent `ReadOnly` trigger, wrong
   requested time, stale source digest, wrong path/index/range/width and
   missing handle. Every failure returns an explicit reason and no
   phase-verified candidate. Reuse existing controls where they already
   cover a condition; avoid duplicating the whole prior test module.
5. Save the command, duration, source/config/wrapper/Makefile/case hashes,
   NVC and Cocotb versions, effective argv, XML/log, new raw FST hash,
   exact live candidate records and control outcomes. If the public batch
   route fails under NVC, preserve that first failure and stop; do not patch
   production or rerun with another backend. A success is fixture-specific
   NVC public phase guarding only. General generated-wrapper binding,
   waveform `ReadOnly`/alias semantics, NVC FST reader, consumers and default
   format remain open under `M2-OBS`.

## Resource budget and coordination

**Exclusive simulator slot required:** at most one native NVC
analysis/elaboration and one short Cocotb run, with a 90-second outer
timeout. At most one bounded conversion of the already committed 498-byte
FST for host-side binding provenance; do not convert the new run's FST.
Focused opt-in/pure tests and diff/syntax checks only. No GHDL/Verilator
build, real processor, broad suite or collection pass. Coordinator must
confirm Wrapper is not using the shared simulator slot before dispatch.
