# Frozen M2-OBS public PicoRV32 saved-FST replay

**Question:** can the already pinned public PicoRV32 FST be selected through the bounded provider in one fresh, explicitly counted conversion? The prior check at `a8a31a2` established saved value agreement but exceeded its two-conversion execution budget during test corrections. This replay is a separate evidence record; do not erase that deviation. `M2-OBS` remains Open.

## Inputs and ownership

Start at clean Inspector tip after `f5f455f`. Pin `tests/fixtures/m2_picorv32_public_saved_fst.fst` SHA-256 `df1267e11d629c9606a574caf90eafb4fc93a0e2e0f3b6663eb5cdcb835f4f2a`, paired VCD SHA-256 `ee122492516fe96a156b0cb1333d6b35b7dc038b5fa0de88428af8a57c497f6d`, and live JSONL SHA-256 `b94918de6d5849f9e8c053b52236e5deb0c6c03a5773fc2fd0d5084b9e117698`. Source digest remains `0836050971b3c6cdd28ac3b1e5719a67fb645161912bef1e472e63995ceb0622`; selected path is `processorci_top.Processor.mem_addr`, width 32, null index, unique ID `D`.

Worker owns only new `tests/test_m2_picorv32_public_saved_fst_replay.py` and new `docs/m2_picorv32_public_saved_fst_replay_checkpoint.md`. Supervisor owns ledger/checklist. No production edit, simulator, fixture rewrite or new trace conversion. Use `/tmp/orca-fixed orchestration ...` for status/questions and final `worker_done`.

## One-conversion acceptance

1. Rehash the committed FST, VCD, live log, accepted retry excerpt and source, and verify the pinned converter. The prior passing XML and public live records are already reviewed; recheck the two rows at 34,002/52,005 ps from committed bytes.
2. One new focused test calls public `observe` exactly once on the 34,002 ps settled request with the admitted source-verified 32-bit binding and exact new FST/VCD pair. Wrap the converter subprocess call to count actual executions and assert exactly one; compare selected waveform bits/known mask/phase/ID/time against the independently attributed live ReadOnly row while retaining the phase distinction. Parse the committed VCD **in memory** for 52,005 ps and compare its settled bits/mask against the second live row. A waveform-only ReadOnly request must remain unresolved with `phase_mismatch`.
3. Pure negative controls may check wrong pin pairs or malformed metadata before the converter starts. They must not call a converter. Record exact commands, count, hashes, result and limits. A failed converting test consumes the one-conversion budget: stop without rerunning it and report the failed evidence. Do not work around the count guard.

Budget: exactly one new bounded converter execution, one focused pytest invocation including the converting test, optional conversion-free pure controls, syntax and diff checks. No simulator slot is needed. This can support a bounded execution record for settled value agreement only; waveform ReadOnly/delta equivalence, physical alias, general source binding, module consumers, and format default remain unresolved.
