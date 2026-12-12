# M2-OBS bounded NVC FST feasibility check

**Status:** prepared from accepted Inspector `d97f56c` under the original
frozen `M2-OBS` row. The master plan asks for the available native NVC
waveform format to be measured. This is one capture/visibility probe, not
a new gate, a production NVC reader, a chosen default, or M3 work. Keep
the 21 IDs and accepted GNU body-only null policy unchanged.

## Concrete question and local capability

Installed `/usr/bin/nvc` reports version 1.23.1 (LLVM 23.1.5) and SHA-256
`d3aa823ab66419f6a962c51a4a06f9e061f4800db104ff479ccd6d38e2567ea0`.
Its local `--help` lists run options `--format={fst,vcd}`, `--wave[=FILE]`
and `--dump-arrays[=N]`. The pinned Cocotb 2.1.0 NVC makefile forwards
non-generic `SIM_ARGS` to the `-r` command; Inspector's accepted neutral
NVC route compiles an ordered VHDL source and wrapper. Can one exact
parity-fixture NVC/Cocotb run emit a bounded, readable FST with observed
internal vector/array and unknown-state representation? No particular
hierarchy path, alias, time unit or reader compatibility is assumed.

## Ownership and pins

- Own only new `tests/test_m2_nvc_fst_feasibility.py` and
  `docs/m2_nvc_fst_feasibility_checkpoint.md`. Do not edit existing
  readers, live adapter, provider, contract, `main.py`, Makefile routing,
  other tests, ledger/checklist, source checkouts or external schemas.
  Supervisor updates the frozen ledger after review.
- Reuse `VHDL_CORE` and `VHDL_WRAPPER` from
  `tests/test_m2_cross_format_parity.py`, SHA-256
  `34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0`
  and `f6e9da8e0522937d504606e5273360d8b85b9ba11d5c7e6fee5608533fb15284`.
  The neutral parity config built by that fixture is SHA-256
  `8f5ac0230bcca793d2b7994a1f2220bc762e1006178cb930ded0c6864d2e154a`.
  Use frontend `nvc`, version `1.23.1`, Cocotb `2.1.0` in
  `/tmp/hdl4b-cocotb-2.1`, and the normal generated neutral NVC Makefile.
  `/usr/bin/fst2vcd` is SHA-256
  `727e1d46c9e0163a2e9fe393dfaab5b73f13915d98d433ffbfc3456ba678c622`.
  Record actual tool versions/hashes again before the run and fail closed
  on a mismatch.

## Finite acceptance or precise limitation

1. Run one opt-in native NVC fixture with the neutral generated Makefile,
   the single make argument `SIM_ARGS=--format=fst --wave=trace.fst --dump-arrays=2`
   (quote it as one shell argument when entered in a shell), and a
   90-second outer timeout. Verify expanded argv: each VHDL analysis,
   wrapper analysis, elaboration, NVC `-r`, VHPI load, and each trace flag
   in the run portion. Preserve the accepted source/config/wrapper bytes;
   do not patch RTL or silently change NVC case/standard settings. If
   NVC rejects one option or a frontend step, record the first error and
   stop under this single-run cap.
2. A short Cocotb case drives the same reset/clock/data sequence as the
   accepted parity checkpoint and asserts top-port values at 5,000 and
   15,000 ps `ReadOnly`. It may inventory internal handles and log exact
   paths, array bounds, widths, bits and visibility errors. It must not
   assert an NVC source-to-live `Binding` from the GHDL fixture mapping,
   infer aliases from equal bits, or fabricate an unavailable internal
   value. Record XML, log, command, effective argv, Makefile and source
   hashes, duration and peak trace size.
3. Require one actual nonempty `trace.fst` with its own raw SHA-256, then
   convert it using the pinned `fst2vcd` with a five-second timeout and
   a finite output cap. Record the raw VCD hash, declared `$timescale`,
   exact paths/IDs/ranges and whether the two checkpoint values and
   `sentinel` unknown state are independently visible and unambiguous.
   Use bounded parsing for these few signals only. Missing array entries,
   unknown-state collapse, duplicate IDs, unsupported time resolution or
   mismatched values are explicit limitations, not zero or a passing
   parity claim. If only top-level signals are observable, report that
   exact visibility boundary.
4. Add small pure negative controls for missing/duplicate selected path,
   conflicting timestamp or timescale, changed ID and malformed/unknown
   bits in the observed VCD subset. Record distinct unresolved outcomes.
   No production FST reader extension is authorized by this probe. Do
   not claim NVC waveform `ReadOnly`/delta equivalence, general array or
   alias mapping, FST unknown-mask support in the existing two-state
   reader, consumer wiring, or a default format. `M2-OBS` remains Open.

## Resource budget and dependency

**Exclusive simulator slot required:** at most one NVC analysis/elaboration
and one short Cocotb run, with one bounded saved-FST conversion and focused
pure negatives. No Verilator/GHDL build, real core, broad pytest or 202-key
collection. Wrapper currently owns the slot for its 64-bit VHDL AXI check;
coordinator may dispatch this probe only after Wrapper review/release.
The output path/format and NVC hierarchy mapping are intentionally
unknown until measured. If the pinned neutral route cannot pass the
listed run flags through to NVC, stop at that precise route dependency
without editing production code in this ticket.
