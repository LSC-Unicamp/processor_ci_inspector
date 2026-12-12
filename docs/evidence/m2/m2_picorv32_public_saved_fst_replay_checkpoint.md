# M2-OBS public PicoRV32 saved-FST replay

**Result:** one fresh, explicitly counted bounded converter execution passed. The public provider selected the pinned FST's 34,002 ps settled waveform value, and in-memory parsing of the committed VCD matched the separately attributed 52,005 ps live value. `M2-OBS` remains Open. This replay is a separate evidence record; it does not erase the prior `a8a31a2` check's four conversions against its two-conversion budget.

## Pins and commands

From clean Inspector tip `0f2160f` (after `f5f455f`), the worker used these read-only checks before pytest:

```sh
sha256sum tests/fixtures/m2_picorv32_public_saved_fst.fst tests/fixtures/m2_picorv32_public_saved_fst.vcd tests/fixtures/m2_picorv32_public_saved_fst_live.jsonl tests/fixtures/m2_picorv32_public_read_batch_retry_excerpt.json /home/gabcro/Code/Processor_CI/RV-Bench/cores/picorv32/picorv32.v /usr/bin/fst2vcd
ls -l /usr/bin/fst2vcd
python -m py_compile tests/test_m2_picorv32_public_saved_fst_replay.py
git diff --check
```

All six digests matched the committed or provider pins:

| Input | SHA-256 |
| --- | --- |
| Saved FST | `df1267e11d629c9606a574caf90eafb4fc93a0e2e0f3b6663eb5cdcb835f4f2a` |
| Paired VCD | `ee122492516fe96a156b0cb1333d6b35b7dc038b5fa0de88428af8a57c497f6d` |
| Live JSONL | `b94918de6d5849f9e8c053b52236e5deb0c6c03a5773fc2fd0d5084b9e117698` |
| Accepted retry excerpt | `c18abacd2dc5e5736c05f39ff33c99c70cd4b30158b0371dd0c6f4e01db77d90` |
| PicoRV32 source | `0836050971b3c6cdd28ac3b1e5719a67fb645161912bef1e472e63995ceb0622` |
| `/usr/bin/fst2vcd` | `727e1d46c9e0163a2e9fe393dfaab5b73f13915d98d433ffbfc3456ba678c622` |

The one focused invocation was:

```sh
PYTHONPATH=. pytest -q tests/test_m2_picorv32_public_saved_fst_replay.py
```

It returned `1 passed in 0.04s`. The test wrapped `fst_observation_reader.subprocess.run` before public `observe`, counted actual subprocess entries, and asserted the converter argv and `executions == 1` immediately after `observe` and at test end. The wrapper prevents any second converter entry. **New conversion count: exactly one.** No simulator ran and no trace conversion was used to create or rewrite a fixture.

## Observations and boundary

The admitted source-verified binding identifies `processorci_top.Processor.mem_addr`, width 32, null index, and unique waveform ID `D`. Public `observe` used the exact new FST/VCD hash pair and selected the 34,002 ps `settled-at-timestamp` waveform: 32 zero bits, all-one known mask, expected path and time. The independently attributed JSONL live row at the same time has those bits and mask with `phase=ReadOnly`. The committed VCD was parsed in memory at 52,005 ps and yielded 32-bit value 4, all-one known mask, unique ID `D`, expected path and time; the second live `ReadOnly` row has the same bits and mask. A waveform-only `ReadOnly` selection remained unresolved with `phase_mismatch`.

This supports a bounded execution record for settled value agreement in this pinned run. It does not establish waveform `ReadOnly` or delta equivalence, physical alias identity, general source binding, module consumers, or a format default. The prior passing XML and public live records retain their earlier review; this replay rechecked only the two relevant live rows against committed bytes.
