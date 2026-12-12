# M2-OBS Verilator live internal visibility check

**Status:** prepared for coordinator dispatch under the frozen `M2-OBS` row.
This is one evidence checkpoint, not a new gate, default format choice, or
entry into M3. Base: clean Inspector `7175a26` or a clean descendant. The
21 fixed IDs, accepted HDL gates, and GNU body-only null policy stay intact.

## Question and existing evidence

The same-fixture FST/GHW checkpoint in
`docs/m2_cross_format_parity_checkpoint.md` extracted source-mapped Verilator
FST values for `u_core.internal_word` and `u_core.words[0..1]` at 5 and 15 ns,
but its Cocotb test read only wrapper ports. The accepted GHDL live checkpoint
`894ada8`/`7175a26` separately established that these internal names and a
VHDL unknown sentinel are readable live under GHDL 6.0/Cocotb 2.1. The
concrete unanswered question is whether Verilator 5.054/Cocotb 2.1 exposes
the **same pinned SystemVerilog internal handles** through VPI/GPI at the
`ReadOnly` checkpoints, and whether each visible value equals the value in
its same-run FST trace. This does not establish alias or delta-phase identity.

## Ownership and pins

- Own only new `tests/test_m2_verilator_live_visibility.py` and
  `docs/m2_verilator_live_visibility_checkpoint.md`. Do not edit `src/`,
  existing tests/docs, ledger/checklist, source checkouts, or neutral contract.
  Use a disposable test directory and an opt-in test.
- Reuse `SV_CORE`, `SV_WRAPPER`, `EXPECTED`, and the Verilator fixture
  construction in `tests/test_m2_cross_format_parity.py` without changing
  core/wrapper/config bytes. Assert SHA-256 core
  `c5ae5537ca8eebc339b1058ccc6719a87efe3c02a5c64b3d386e3b2fbd510baf`,
  wrapper `942c262e5d7090213f904edc7d6336669886969f3c1b62fb8cd7490a76cdc827`,
  config `01ca1e33fe490e178f4abb113d472509060f35df8f6185ac89894314c04bdff3`.
  Record the new Cocotb module and generated Makefile hashes separately.
- Pin `/usr/bin/verilator` version 5.054, `/usr/bin/fst2vcd`, and the
  isolated `/tmp/hdl4b-cocotb-2.1/bin/python` and `cocotb-config` version
  2.1.0. Capture effective compile/run argv, including exactly one
  `--trace-fst`, the VPI visibility flags, and the FST run option. Fail
  before building if these prerequisites are unavailable.

## One-run observation and classification

- Use the same source-defined reset and free rising edges at 5,000 and
  15,000 ps (`data_in=0xA3`). In Cocotb `ReadOnly`, assert actual top-port
  values and log actual `get_sim_time(unit="ps")`, phase, handle paths,
  declared widths/index range where exposed, and bit values for
  `u_core.internal_word`, `u_core.words[0]`, and `u_core.words[1]`.
  Expected values are `00/00/55` and `A3/A3/5C` respectively. Do not log
  expected constants as if they were live reads.
- Classify each requested internal value as `visible with exact bits`,
  `missing/unexposed`, `ambiguous index or width`, or `read error`. A missing
  handle is a documented visibility result, not zero. A visible handle that
  differs from the source oracle fails the focused test.
- Convert the **same-run** nonempty FST with `/usr/bin/fst2vcd`. Parse only
  the three exact source-mapped paths and their unique identifiers, widths,
  array indices, and `$timescale 1ps`; reject ambiguous or absent mapping.
  Compare waveform values at both times only when live path/index/width
  identity is verified. Record all-known masks explicitly as two-state
  evidence, never as proof of `X/Z/U` handling. Pin FST/VCD hashes and sizes.
- Save the exact run command, frontend argv, source/config/Makefile hashes,
  XML result, live records, converted values, comparison status, and
  visibility limits in a machine-readable disposable report and in the
  checkpoint document. If the full pytest fails and a reader-only correction
  is made later, report the first failure and later host-only result
  separately; do not call that a passing end-to-end pytest.

## Budget and disposition

At most **one small Verilator/FST compile and one Cocotb run**, with a
90-second subprocess wall cap, then read-only extraction on that capture.
No GHDL/NVC build, real processor, broad pytest, 202-key collection, or
production reader. This task requires the **exclusive shared simulator slot**;
Wrapper AXI ordering dispatch `ctx_bbb774d59d92` currently owns it, so
dispatch only after Wrapper review and release. Run no simulator during
brief preparation. Commit only the two owned files and report exact test
outcome and limits. Keep `M2-OBS` Open: even six live/FST matches would not
prove FST unknown masks, source alias identity, delta/ReadOnly phase
equivalence, or a production reader/fallback selection.
