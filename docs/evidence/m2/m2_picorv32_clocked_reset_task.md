# M2-OBS PicoRV32 clocked-reset progression check

**Base:** clean Inspector `581d0ef`. This is a new opt-in, finite check under
the frozen 21-ID `M2-OBS` gate. The previous failed XML, zero-address traces,
raw hashes and `source_verified=false` dispositions in
`docs/m2_picorv32_live_fst_binding_checkpoint.md` and
`docs/m2_picorv32_progression_checkpoint.md` remain unchanged. No previous
capture is promoted, no production default or consumer changes, and the
accepted 17-null License policy is untouched.

## Exact question and source pins

Can a response-aware PicoRV32 run with reset asserted across at least two
actual **rising `sys_clk` edges** produce two distinct accepted instruction
fetch addresses, then independently tie `processorci_top.Processor.mem_addr`
live `ReadOnly` rows to unique same-run FST settled events at those physical
checkpoints? The wrapper's source association is `.mem_addr(core_addr)`,
`.mem_valid(core_stb)`, `.mem_ready(_core_ack)`, and
`.mem_rdata(_core_data_in)`; its `.mem_instr()` output is unconnected at the
wrapper but may be observed at the exact internal Cocotb handle if visible.

Preflight pin and stop on a change: published Pico config SHA-256
`5d1ebde8a445dccafb619c42a8c10780b9bbcf96d79c13728da13091216d50d1`,
selected core checkout HEAD `87c89acc18994c8cf9a2311e871818e87d304568`,
`picorv32.v` SHA-256
`0836050971b3c6cdd28ac3b1e5719a67fb645161912bef1e472e63995ceb0622`,
wrapper SHA-256
`a65ce8b18ab0bfc84589ae9e6f52f7678566c2d45f6c423ca89ef5dc3f8d8bae`.
Check selected tracked files clean. Pin actual Verilator, `fst2vcd`, Cocotb,
generated Makefile, scratch input and original test bytes. Require the prior
neutral selected-source order, top `processorci_top`, `-DSIMULATION`, the
same visibility/trace flags and one `--trace-fst`; record full actual argv.

## Child ownership, run and stop rule

Use a separate child worktree and isolated `/tmp` build root. Own only new
`tests/test_m2_picorv32_clocked_reset.py`,
`tests/fixtures/m2_picorv32_clocked_reset_excerpt.json`, and
`docs/m2_picorv32_clocked_reset_checkpoint.md`. Do not edit existing code,
tests, fixtures, source checkouts, ledger or checklist. Commit and report the
full SHA, file list, result and limits. Retain raw log, XML, FST, VCD, live
rows, frontend argv, Makefile, scratch config and run test source through
supervisor review; commit a compact attributed excerpt, not the raw trace.

At launch check MemAvailable >= 12 GiB and `/tmp` available >= 4 GiB. Use at
most **one** serial `make -j1` Verilator compile/Cocotb run under 150 seconds
and **one** bounded FST conversion. Cap stimulus at 100 core cycles and 1 us.
Record combined elapsed time, peak process RSS, FST/VCD final bytes and
scratch-root bytes. This is the sole Inspector heavy job while active and may
coexist with one Wrapper heavy job in a separate root.

The Cocotb case must hold reset active for at least two complete rising clock
edges, recording each edge time and reset state, then release it before the
first request response. In each later low phase, observe `core_stb`,
`core_we`, `core_sel`, `core_addr`, and internal `Processor.mem_instr`; drive
`core_ack` and `core_data_in` only for a valid read request, using a fixed
reviewed program with NOP words at addresses 0 and 4 and a bounded loop at 8.
Record the pre-edge request, driven response, qualifying edge and accepted
instruction handshake separately. Do not count an address or asserted ACK
alone as an accepted fetch. Treat a missing internal `mem_instr` handle,
unqualified protocol, duplicate/ambiguous handshake, bad reset edge, or fewer
than two distinct accepted instruction addresses as unresolved and stop at the
single run budget. Do not rerun with a revised stimulus in this assignment.

For the first two distinct accepted instruction addresses, sample the exact
32-bit `[31:0]` `processorci_top.Processor.mem_addr` and separate
`processorci_top.core_addr` after Cocotb `ReadOnly`; record timestamp, phase,
path, index/range, visibility, bits and known mask. Require a unique
`Processor` instance and exact internal `mem_instr` attribution. Convert the
actual FST once with pinned converter, verify raw FST and VCD hashes,
complete declarations, physical timescale, unique selected internal path/ID/
range, and unambiguous last event at each sampled time. Compare independently
attributed settled waveform bits/mask to live rows without relabeling the
waveform as `ReadOnly` or inferring physical alias identity from equal bits.

Saved-artifact source-only controls must reject changed source/wrapper/run/
trace pins, wrong source association or instance count, altered reset-edge
record, missing/wrong/duplicate instruction handshake or address, wrong live
path/index/width/time/phase, top-port decoy, duplicate/wrong trace ID/range,
and mutated event. If a positive artifact is unavailable, report which of
these controls could only be specified rather than exercised. `M2-OBS` stays
Open even on a fixture-specific positive result: general mapping, alias/
delta-phase semantics, cross-format handling, consumer wiring and format
selection remain outside this check.
