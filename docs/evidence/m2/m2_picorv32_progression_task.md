# M2-OBS PicoRV32 response driven progression check

**Base:** clean Inspector `2298d0f`. This is one finite follow-up within the
frozen 21-ID `M2-OBS` row. The previous checkpoint
`docs/m2_picorv32_live_fst_binding_checkpoint.md` saw the exact internal
`mem_addr` live path and FST ID `D` at 5,000 and 100,000 ps, but it stayed
zero after nine cycles. Its `source_verified=false` disposition remains in
force until a new run independently passes all checks below. No production
default, License change, consumer switch, or additional gate is authorized.

## Pinned question and inputs

Can a response-aware bounded bus model cause at least two **distinct valid
instruction-address transactions** at the PicoRV32 wrapper, with matching
32-bit `processorci_top.Processor.mem_addr` live `ReadOnly` samples and
same-run FST settled values at those physical times? The wrapper connects
`Processor.mem_valid` to `core_stb`, `mem_ready` to `_core_ack`, `mem_rdata` to
`_core_data_in`, and `.mem_addr(core_addr)` in its `SIMULATION` branch. The
published config has no `sim_files` override and selects sole `picorv32.v`.

Before build, verify config SHA-256
`5d1ebde8a445dccafb619c42a8c10780b9bbcf96d79c13728da13091216d50d1`,
core checkout HEAD `87c89acc18994c8cf9a2311e871818e87d304568`,
selected `picorv32.v` SHA-256
`0836050971b3c6cdd28ac3b1e5719a67fb645161912bef1e472e63995ceb0622`,
and wrapper SHA-256
`a65ce8b18ab0bfc84589ae9e6f52f7678566c2d45f6c423ca89ef5dc3f8d8bae`.
Check selected tracked files clean. Pin actual Verilator 5.054, `fst2vcd`,
Cocotb 2.1.0, generated Makefile and run test bytes. Match the accepted
PicoRV32 neutral selected-source order and visibility argv from the prior
checkpoint; require `-DSIMULATION`, `--vpi`, `--public-flat-rw`, trace flags,
`--trace-fst`, top `processorci_top` and no unreviewed defines. Stop on a
changed pin, source role, macro branch or effective argv.

## Exact ownership and one-run budget

Work in a separate child worktree. Own only new
`tests/test_m2_picorv32_progression.py`,
`tests/fixtures/m2_picorv32_progression_excerpt.json`, and
`docs/m2_picorv32_progression_checkpoint.md`. Do not change the old Pico
capture, production, existing fixtures/tests, source checkouts, ledger or
checklist. Commit and report exact SHA, file list and focused results; retain
actual raw log, XML, FST, VCD, live rows, Makefile, scratch input and original
run test source in an isolated `/tmp` root through High review.

Use at most **one** serial `make -j1` Verilator compile plus **one** Cocotb
run, combined timeout 150 seconds, and **one** bounded FST conversion.
Stop after 100 core cycles or 1 us of simulated time. Use a minimal read-only
program, for example one reviewed 32-bit NOP at addresses 0 and 4 followed
by a bounded loop, with a deterministic bus response only when `core_stb`
is asserted. Drive `core_ack` and `core_data_in` at a legal pre-edge phase;
record each accepted request with cycle/time, address, select, write flag,
response data and handshake. Do not infer instruction activity from address
alone: require two distinct accepted instruction fetches, or an independently
attributed core `mem_instr` handle if the wrapper does not expose it. If the
visible wrapper protocol cannot distinguish instruction from data traffic,
report that limit and leave instruction progression unresolved. No speculative
second stimulus or rerun after a failure.

At each distinct accepted instruction address, sample the exact
`processorci_top.Processor.mem_addr` 32-bit `[31:0]` live handle and separate
`processorci_top.core_addr` after the test's own `await ReadOnly()`. Record
exact simulator timestamp, phase, visibility, path, index/range, bits and
known mask. Require unique `Processor` instance and no top-port substitution.
After conversion, verify actual FST/VCD hashes, complete VCD declarations,
timescale, exactly one selected internal declaration with unique ID and
`[31:0]`, and unambiguous last event at each physical checkpoint. Compare
settled FST-derived bits/mask with separately attributed live rows, retaining
`ReadOnly` and `settled-at-timestamp` as different phase labels. Equal values
alone do not prove alias identity or waveform `ReadOnly`/delta equivalence.

Use saved-artifact source-only controls for changed config/core/wrapper/run/
trace pins, wrong association or instance count, wrong live path/index/width/
time/phase, top-port decoy, wrong/duplicate trace ID or range, event mutation,
and missing, duplicated or noninstruction handshake. Fail closed with no
`source_verified=True` binding if any required proof is absent or both
addresses remain equal. Include exact file and report hashes, XML status,
compile argv, max process RSS, elapsed build/run time, final FST/VCD bytes,
and scratch-root bytes. Check MemAvailable >= 12 GiB and `/tmp` available
>= 4 GiB before launch; pause without building below either floor. This is
the sole Inspector heavy job while active, using a separate build root.

Even a passing two-address result is fixture-specific source/live/settled
trace binding evidence. It does not prove general wrapper mapping, backend
alias rules, waveform phase equivalence, unknown-state parity, consumer
wiring or a production default; leave `M2-OBS` Open.
