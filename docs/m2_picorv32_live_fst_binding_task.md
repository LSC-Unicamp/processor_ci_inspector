# M2-OBS bounded PicoRV32 live/FST binding capture

**Base:** accepted Inspector `5688fb1` plus the assignment-only commit
`e612cbd`. This is one existing `M2-OBS` increment, not a new gate. A separate
source-only binding-admission child owns other files. The main coordinator
permits one bounded Inspector simulator job concurrently with one bounded
Wrapper job; this assignment uses Inspector's sole heavy job.

## Question and pins

Can the previously source-reviewed PicoRV32 output port
`processorci_top.Processor.mem_addr` be observed as a 32-bit live Cocotb
handle after `ReadOnly`, and independently located by one unique same-run
FST declaration/ID with matching settled values at two physical times? The
wrapper directly associates `.mem_addr(core_addr)` in the `SIMULATION` branch.
Equal values do not prove an alias or waveform `ReadOnly` phase.

Before build, verify the exact source pins from
`docs/m2_real_wrapper_binding_boundary.md`: config
`5d1ebde8a445dccafb619c42a8c10780b9bbcf96d79c13728da13091216d50d1`,
core checkout HEAD `87c89acc18994c8cf9a2311e871818e87d304568`,
`picorv32.v` `0836050971b3c6cdd28ac3b1e5719a67fb645161912bef1e472e63995ceb0622`,
wrapper `a65ce8b18ab0bfc84589ae9e6f52f7678566c2d45f6c423ca89ef5dc3f8d8bae`.
The config selects one authored `picorv32.v`, no `sim_files` override and top
`picorv32`. Verify selected tracked files are clean. Pin actual Verilator,
`fst2vcd`, Cocotb, generated Makefile and test source versions/hashes before
execution; report a changed or unavailable pin as unresolved. Use the
accepted neutral route and the exact visibility flags documented in
`docs/m2_ibex_live_fst_binding_task.md`, with only Pico-specific source,
wrapper, configuration, test module, scratch paths and required `--trace-fst`
differences. Verify actual effective argv rather than trusting config text.

## Child ownership and bounded validation

Work in a separate child worktree. Own only new
`tests/test_m2_picorv32_live_fst_binding.py`,
`tests/fixtures/m2_picorv32_binding_excerpt.json`, and
`docs/m2_picorv32_live_fst_binding_checkpoint.md`. Do not edit production,
existing tests or fixtures, source checkouts, assignment files, ledger or
checklist. Commit and report the full SHA, exact changed files and run result.
Keep raw log, XML, FST, VCD, Makefile and scratch input in an isolated `/tmp`
root for High review, but do not commit a large trace.

Run at most **one** serial Verilator compile plus **one** short Cocotb run,
`make -j1`, under a 150-second combined timeout, followed by at most one
bounded FST conversion. Use a bounded clock/reset and minimal read response;
stop by 100 core cycles. Prefer two checkpoints with distinct address values
so that time correlation is nontrivial. If progression fails, retain exact
partial observation and do not broaden stimulus or rerun. Require one passing
XML case before admitting a binding. Capture `/usr/bin/time -v` peak process
RSS and elapsed times where practical, final trace/scratch sizes, and check
MemAvailable >= 12 GiB and `/tmp` available >= 4 GiB before launch; pause
without building below either floor. Keep the build root separate from
Wrapper's and the source-only child.

At each checkpoint, after the test's own `await ReadOnly()`, record exact
simulator time, live `Processor.mem_addr` path, visibility, index/range, width,
bits and known mask, and the wrapper `core_addr` path/width/bits separately.
Require unique `Processor` instance and exact selected 32-bit internal path;
no top-port substitution. Convert the actual FST with a pinned converter
under a timeout and output-size cap. Record actual FST and VCD hashes, exact
timescale, unique selected declaration path/ID/range and last event through
each checkpoint, comparing settled waveform bits/mask to separately captured
live rows. Preserve `ReadOnly` versus `settled-at-timestamp` labels.

After the run, use only saved artifacts for source-only negatives: stale
config/core/wrapper/test/trace pin, altered association, absent or duplicate
instance, wrong live path/index/width/time/phase, duplicate or wrong trace
ID/range, event mutation, and equal-value decoy. A failed negative or missing
identity makes binding unresolved. Include exact report/source/trace hashes
and the limitations: fixture-specific binding only, no alias or delta-phase
proof, no general Pico mapping, no consumer wiring, and no default format.
Leave `M2-OBS` Open.

Do not run a second Inspector heavy job, GHDL/NVC, a second format, a broad
collection, or a production default change. Stop at the first pinned-input,
resource, build or observation failure and report it truthfully.
