# M2-OBS bounded Verilator FST/VCD cost comparison

**Status:** prepared from accepted Inspector `6d943e4`. This is one finite
measurement toward the master plan §4 format decision, using the pinned
SystemVerilog parity fixture. It is not a production default change, a
waveform `ReadOnly` phase claim, or `M2-OBS` closure. Keep 21 gate IDs and
the accepted GNU body-only null policy unchanged.

## Question and current evidence

The accepted Verilator/FST live checkpoint
`docs/m2_verilator_live_visibility_checkpoint.md` recorded six same-run
settled value matches and a 679-byte FST. The earlier cross-format run
`docs/m2_cross_format_parity_checkpoint.md` reported a 10.369-second
Verilator build/run wall time, but it was not a paired FST versus VCD cost
comparison and did not measure peak memory. The master plan requires
measured correctness, visibility, runtime, memory and trace size before
choosing a default. For the **same pinned fixture and stimulus**, what are
the separate build and simulation wall times, peak process RSS, and final
FST/VCD sizes, and do both modes retain the exact internal observations?

Use the unchanged `SV_CORE` (SHA-256
`c5ae5537ca8eebc339b1058ccc6719a87efe3c02a5c64b3d386e3b2fbd510baf`)
and `SV_WRAPPER` (`942c262e5d7090213f904edc7d6336669886969f3c1b62fb8cd7490a76cdc827`)
from `tests/test_m2_cross_format_parity.py`. Use byte-identical
`LIVE_TEST` (`9f404061b4126b0310dea4c00cf29ef7d19ec868d9d74a43c8fa6dada371a841`)
from `tests/test_m2_verilator_live_visibility.py`; it drives the same two
5,000/15,000 ps checkpoints, asserts top ports, and records actual internal
live paths/index/width/bits. Preflight `/usr/bin/verilator` SHA-256
`d74a5f9cbe9665135fcdcfe2415894e26951d98eb5f01621c38955e6845003d9`
(`5.054`), `/usr/bin/time` SHA-256
`ccc576561484fe2c3f83bbceabfeba78408e59ac9c9a8161ad2a017b1037663d`
(GNU Time 1.10), `/usr/bin/fst2vcd` SHA-256
`727e1d46c9e0163a2e9fe393dfaab5b73f13915d98d433ffbfc3456ba678c622`,
and isolated Cocotb 2.1.0. If an exact dependency changes, stop before
building and report the mismatch.

## Ownership and finite acceptance

- Own only new `tests/test_m2_verilator_format_cost.py` and new
  `docs/m2_verilator_format_cost_checkpoint.md`. Do not edit production
  Makefile generation, simulation, readers, contract, provider, existing
  tests/fixtures, ledger/checklist, source checkouts or schemas. The
  supervisor will review the result and update the ledger.
- Create two isolated scratch roots from the same source, wrapper and
  Cocotb case bytes. Generate neutral Makefiles through the existing
  production function. FST config carries exactly one schema-supported
  `--trace-fst` compile token; VCD config omits that token. Both retain
  the required visibility flags and pass exactly `SIM_ARGS=--trace` at
  runtime. Record effective config, Makefile, source, case and frontend
  argv hashes. Fail closed if flags, tool versions or source bytes differ
  beyond this intended format choice. Do not rewrite a generated Makefile.
- For each mode, profile **one** serial `make -j1 -f <Makefile>
  sim_build/Vtop` build and **one** serial `make -j1 -f <Makefile>
  regression` run with `/usr/bin/time` using separate output files for
  elapsed seconds and maximum resident size in KiB. Set the isolated
  Cocotb environment, `COCOTB_HDL_TIMEUNIT=1ns`,
  `COCOTB_HDL_TIMEPRECISION=1ps`, and distinct XML/result paths. Cap each
  subprocess at 90 seconds. Verify that the second Make invocation did
  not compile again. Report GNU Time's peak **process** RSS for the
  invoked build/run command; do not call it whole-host or simultaneous
  process-tree peak. Keep build and run costs separate. Record final trace
  byte sizes, never call final size peak bytes.
- Require one passing Cocotb XML and the exact two attributed live rows
  for each mode. Check all three internal handles at both times against
  their source-defined bits, paths, index and width. Require one `dump.fst`
  for FST and one `dump.vcd` for VCD; reject missing, empty or wrong-format
  artifacts. Convert the FST at most once with the pinned bounded
  converter, then parse both VCD representations with the existing
  source-bound reader subset. Compare the six selected settled bits and
  known masks across formats. Distinct trace IDs are allowed only with
  independent source/path/index/width proof; equal values alone cannot
  establish aliases. Keep waveform-only `ReadOnly` requests unresolved.
- Include pure negative checks for a missing or duplicated format flag,
  changed source/case, missing trace or XML, nonzero XML failures, absent
  or malformed elapsed/RSS metric, wrong live path/index/width/time,
  selected-event ambiguity, and a changed trace pin. These controls must
  not launch additional builds or simulation. Record commands, exact
  tool and artifact hashes, wall/RSS/size table, six comparisons, failures
  and limits. If split build/run Make targets cannot be used without a
  duplicate build, stop at that exact blocker; do not silently count an
  extra compile or infer a cost comparison from unequal workloads.

## Resource boundary and decision

**Requires the exclusive simulator slot after Wrapper releases it.** At
most two Verilator builds and two short Cocotb runs, serially, plus one
bounded FST conversion and focused pure tests. No collection pass or real
core run. This tiny fixture can establish only a measured local FST/VCD
tradeoff; it cannot select the production default by itself. Report which
master-plan criteria remain unmet for representative designs and other
backends, especially waveform phase/alias proof, general bindings,
unknown-state coverage, consumer wiring and comparable cost evidence.
Keep `M2-OBS` Open.
