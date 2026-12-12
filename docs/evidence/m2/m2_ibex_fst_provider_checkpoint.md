# M2-OBS Ibex saved-FST provider checkpoint

This checkpoint answers one fixture-specific question. The already admitted public `Binding` for `Processor.instr_addr_o` selects `processorci_top.Processor.instr_addr_o`, ID `J#`, width 32, no index. The reader now accepts this exact source and FST pair through the public `observe` path. It yields all-known `0x80` at 5,000 ps. Parsing the pinned saved VCD in memory yields the same value at 15,000 ps. The selected event is at tick 0, and the trace timescale is exactly 1 ps. Waveform-only `ReadOnly` remains unresolved with `phase_mismatch`; an independently attributed live candidate is subject to the existing selection contract.

## Pins and finite boundary

| Item | Pin or limit |
| --- | --- |
| Source | `/home/gabcro/Code/Processor_CI/RV-Bench/cores/ibex/rtl/ibex_top.sv`, 55,792 bytes, SHA-256 `4ac2430fa4467bf9be66afc90465240c216f36d0158ec6d0f7064bb36d9a200e` |
| Saved FST | `/tmp/m2-ibex-live-fst-49977827/dump.fst`, 30,497 bytes, SHA-256 `a39e8157de8c8535e6992b9304f0c5ef6d5d1f593cdc7745a6495788fdccb5b2` |
| Saved VCD | `/tmp/m2-ibex-live-fst-49977827/dump.vcd`, 186,216 bytes, SHA-256 `824ac4489feed7881bb8c3d64d264c3269b596dcdc4fc7a3fde163ea0aadae53` |
| Converter | `/usr/bin/fst2vcd`, SHA-256 `727e1d46c9e0163a2e9fe393dfaab5b73f13915d98d433ffbfc3456ba678c622` |
| Ibex limits | Source 64 KiB, FST 32 KiB, VCD 192 KiB, converter timeout 5 s |

The Ibex parser validates every declaration's range width, shared ID width, and event bits. It permits the saved VCD's `struct` scopes, unselected shared IDs and nonzero-low ranges while requiring a unique selected path and ID. The converter output must match the pinned saved VCD byte for byte except for text in its leading `$date` block. Date normalization strips only a strict leading block from both byte strings; every byte after it, including whitespace, declarations, timescale and events, must match. A missing saved artifact is unsupported.

The old 8-bit/NVC and PicoRV32 limits and behavior remain separate. This checkpoint does not establish general 32-bit support, physical alias identity, waveform `ReadOnly` or delta parity, ISA or signature inference, consumer rollout or a format default. M2-OBS remains Open, with 21 fixed IDs and 17 unresolved License mains.

## Commands and conversion budget

One actual `fst2vcd` subprocess was invoked, through `python -m pytest -q tests/test_m2_ibex_fst_provider.py`; the focused suite passed 12 tests at the time of the replay. Subsequent parser and error controls use saved VCD bytes or a mocked subprocess. No other test command below invoked the real converter. **Supervisor review:** the worker then added the bounded saved-VCD read in `read_observation`, after that one real conversion. The final code passed the pure controls (91 pass, 7 converter cases deselected), but its full real-conversion path was not rerun within this task's one-conversion budget. The real conversion result therefore proves the preceding revision; final-code end-to-end provider execution remains pending a fresh bounded replay.

| Command | Outcome |
| --- | --- |
| `pytest -q tests/test_m2_ibex_fst_provider.py -k 'not one_counted'` | Collection error: direct `pytest` did not put `src` on the import path. |
| `python -m pytest -q tests/test_m2_ibex_fst_provider.py -k 'not one_counted'` | Initial mutation expectations: 2 failed, 9 passed, 1 deselected; corrected expectations and duplicate insertion. |
| `python -m pytest -q tests/test_m2_ibex_fst_provider.py` | 12 passed; one actual conversion. |
| `python -m pytest -q tests/test_m2_ibex_fst_provider.py tests/test_fst_observation_reader.py tests/test_m2_picorv32_fst_reader.py tests/test_observation_contract.py tests/test_m2_ibex_public_binding_admission.py -k 'not one_counted and not pinned_fst_selects and not reader_uses_another and not pinned_observe_selects'` | 91 passed, 7 deselected; no actual conversion. |
| `python -m pytest -q tests/test_m2_ibex_fst_provider.py -k 'not one_counted'` | 12 passed, 1 deselected after the final bounded-read edit; no actual conversion. |
| `python -m py_compile src/fst_observation_reader.py tests/test_m2_ibex_fst_provider.py` | Passed. |
| `git diff --check` | Passed. |
