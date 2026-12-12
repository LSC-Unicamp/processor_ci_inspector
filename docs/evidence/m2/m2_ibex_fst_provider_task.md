# Frozen M2-OBS real Ibex saved-FST provider check

**Base:** clean Inspector commit `1855be4`. **Current disposition:** one exact real Ibex public `Binding` is admitted at `8f55654`; the bounded FST reader still recognizes only 8-bit fixtures and exact PicoRV32 32-bit captures. M2-OBS is Open with 21 fixed IDs and 17 unresolved License mains.

## Exact question

Can the public `observe` path return a settled-at-timestamp candidate for the already admitted 32-bit Ibex `Processor.instr_addr_o` binding from the saved 30,497-byte FST, while refusing waveform-only `ReadOnly`? The Ibex address was constant 0x80 at both 5,000 and 15,000 ps. This is one fixture-specific value/reader check, not a new capture or phase equivalence proof.

## Worker ownership and budget

Own only `src/fst_observation_reader.py`, new `tests/test_m2_ibex_fst_provider.py`, and new `docs/m2_ibex_fst_provider_checkpoint.md`. No other production, test, fixture, ledger or checklist edits. No simulator, Verilator preprocessing, or GHW work. At most **one** actual `fst2vcd` subprocess in this task, counted and logged; use the saved VCD bytes for all other parser and mutation tests. Do not run other tests that invoke a real converter. Run the new focused test plus directly implicated pure parser/contract/provider tests with conversion cases deselected, syntax and diff checks. Record exact commands, count and outcomes. Use `/tmp/orca-fixed orchestration ...` for status and `worker_done`; commit all owned files before reporting.

## Pins and finite reader profile

- Source: `/home/gabcro/Code/Processor_CI/RV-Bench/cores/ibex/rtl/ibex_top.sv`, SHA-256 `4ac2430fa4467bf9be66afc90465240c216f36d0158ec6d0f7064bb36d9a200e`, 55,792 bytes. Binding: exact public `admit_binding` result proven in `tests/test_m2_ibex_public_binding_admission.py`, with logical `Processor.instr_addr_o`, path `processorci_top.Processor.instr_addr_o`, selected ID `J#`, no index, width 32.
- Saved raw FST `/tmp/m2-ibex-live-fst-49977827/dump.fst`: 30,497 bytes, SHA `a39e8157de8c8535e6992b9304f0c5ef6d5d1f593cdc7745a6495788fdccb5b2`; saved VCD `dump.vcd`: 186,216 bytes, SHA `824ac4489feed7881bb8c3d64d264c3269b596dcdc4fc7a3fde163ea0aadae53`; pinned converter `/usr/bin/fst2vcd` SHA `727e1d46c9e0163a2e9fe393dfaab5b73f13915d98d433ffbfc3456ba678c622`.
- Explicit Ibex limits may be finite and higher than Pico's: source at most 64 KiB, FST at most 32 KiB, VCD at most 192 KiB. Keep old eight-bit/NVC/Pico limits and behavior unchanged. The full saved VCD has 3,302 declarations, 2,172 distinct IDs with 168 shared unselected IDs, unselected widths up to 1,024, and four valid nonzero-low ranges such as `[31:1]`; selected `J#` occurs once with `[31:0]`. Validate all declarations structurally (range width equals high-low+1, same-ID width consistent), require unique selected path and ID, and reject malformed syntax, changed selected path/ID/range/width/event, duplicate selected ID, nonmonotonic/ambiguous selected times, invalid bits, wrong source/trace/converter pin, oversized input/output, timeout and converter error. Preserve exact 1 ps physical-time proof and known mask.
- One real public `observe` call may exercise the single conversion at 5,000 ps. Parse the separately pinned saved VCD in memory for 15,000 ps and mutation controls. If the new conversion differs only in a strict leading `$date` block, use a documented, fail-closed date-only normalization tied to the saved VCD; declarations, events, whitespace outside that block and timescale must remain byte-identical. Any other drift is unsupported. Do not broaden old profiles implicitly.
- The settled waveform result must select all-known 0x80 with exact source/path/ID/width/time proof. For a `ReadOnly` request, waveform alone must remain unresolved with `phase_mismatch`; an independently attributed live candidate may select separately. A missing saved artifact is unsupported, not a pass.

No general 32-bit reader support, physical alias identity, waveform `ReadOnly`/delta parity, ISA/signature inference, consumer rollout or format default follows. Preserve previous failed/limited evidence and M2-OBS Open.
