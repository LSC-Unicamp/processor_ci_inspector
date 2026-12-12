# Frozen M2-OBS final-code Ibex provider replay

**Result:** the final bounded saved-VCD reader code passed its one authorized real public provider replay. Exactly one counted `fst2vcd` conversion ran through public `observe`, selecting the pinned FST's settled `0x80` at 5,000 ps; in-memory saved-VCD parsing matched the same value at 5,000 ps and 15,000 ps without another conversion. This completes the final-code end-to-end execution that `m2_ibex_fst_provider_checkpoint.md` left pending after its bounded saved-VCD read edit. `M2-OBS` remains Open.

## Pins and pre-execution rehash

Replayed from clean Inspector tip `0033304b9651ecff0f2e670f8033b38d3e377b0d` ("Freeze final-code Ibex provider replay"), base `4ed29fdcb733e9e0a65a98aa6fa2a4bf4cbe2b84`, reader profile introduced at `c8aa81ac243dd922383d401605c1a6140164ae00`. `src/fst_observation_reader.py` and `tests/test_m2_ibex_fst_provider.py` are byte-identical to `c8aa81a` at HEAD; the working tree was clean before and after the run. Environment: Python 3.13.2, pytest 9.2.0, Linux.

Before execution the worker rehashed the exact accepted bytes:

```sh
sha256sum /home/gabcro/Code/Processor_CI/RV-Bench/cores/ibex/rtl/ibex_top.sv \
  /tmp/m2-ibex-live-fst-49977827/dump.fst /tmp/m2-ibex-live-fst-49977827/dump.vcd \
  /usr/bin/fst2vcd src/fst_observation_reader.py
```

| Input | Bytes | SHA-256 |
| --- | --- | --- |
| Accepted source `ibex_top.sv` | 55,792 | `4ac2430fa4467bf9be66afc90465240c216f36d0158ec6d0f7064bb36d9a200e` |
| Saved FST `dump.fst` | 30,497 | `a39e8157de8c8535e6992b9304f0c5ef6d5d1f593cdc7745a6495788fdccb5b2` |
| Saved VCD `dump.vcd` | 186,216 | `824ac4489feed7881bb8c3d64d264c3269b596dcdc4fc7a3fde163ea0aadae53` |
| Converter `/usr/bin/fst2vcd` | 43,352 | `727e1d46c9e0163a2e9fe393dfaab5b73f13915d98d433ffbfc3456ba678c622` |
| Final code `src/fst_observation_reader.py` | 16,902 | `a0bd155ad8906382779812e31df24a79b66106079a65928aa2150bc7cb37f8b7` |

All five digests matched the pins recorded in `m2_ibex_fst_provider_checkpoint.md` (`IBEX_SOURCE_SHA256`, `IBEX_FST_SHA256`, `IBEX_VCD_SHA256`, `CONVERTER_SHA256`). Code pins: git blob `93f12ff9e03e3420c580c1154a893b7d1290e804` for the reader and `07bceb63a53e28431910bf71f6d6b39e945b9a96` for the test.

## Commands and conversion budget

Collection check (no conversion), from the repository root:

```sh
python -m pytest --collect-only -q tests/test_m2_ibex_fst_provider.py -k one_counted
```

selected exactly `test_one_counted_public_ibex_replay` (1 of 13 collected, 12 deselected). The one authorized execution was:

```sh
python -m pytest -q tests/test_m2_ibex_fst_provider.py -k one_counted
```

It returned `1 passed, 12 deselected in 0.04s` with exit code 0. A pytest-asyncio `asyncio_default_fixture_loop_scope` deprecation warning was emitted by the installed plugin; it is unrelated to this test. No other conversion-capable test ran: the mutation, duplicate, pin/limit and mocked-converter controls were deselected, and the mocked controls never invoke the real converter anyway.

The test wrapped `reader.subprocess.run` before public `observe`, counted actual subprocess entries, asserted the argv `(str(CONVERTER), str(FST))`, and asserted `count == 1` immediately after `observe` and again at test end; any second entry fails the budget. The test also rehashed the converter bytes inside the run. **Conversion count: exactly one.** No simulator ran and no Verilator preprocessing occurred.

## Observations

The admitted source-verified binding selects `processorci_top.Processor.instr_addr_o`, width 32, null index, unique waveform ID `J#`. Public `observe` returned `reader_reason is None` and selected the waveform evidence: source `waveform`, path `processorci_top.Processor.instr_addr_o`, bits `00000000000000000000000010000000` (settled `0x80`), all-one known mask (32 of 32), phase `settled-at-timestamp`, time 5,000 ps. The selected event is the sole `J#` value change, located at tick 0 of the trace; the trace timescale is exactly 1 ps.

In-memory parsing of the pinned saved VCD matched the same candidate at both 5,000 ps and 15,000 ps without invoking the converter again: same source digest, path, ID `J#`, width 32, bits, phase-verified `settled-at-timestamp` state, `time_ticks` equal to the requested time, and the 1 ps timescale proof. A waveform-only `ReadOnly` selection at either time remained unresolved: `selected_source == "unresolved"` with the single rejection `("waveform", "phase_mismatch")`.

## Boundary

This replay establishes only the saved fixture's settled `0x80` value at 5,000 ps through public `observe`; the 15,000 ps check is saved-VCD parsing already covered by the earlier checkpoint, not another conversion. The constant address, physical alias identity, waveform `ReadOnly`/delta parity, broader source mapping, module consumers, ISA/signature inference, and the production format default remain unresolved.

The earlier pre-final result is preserved as a separate record in `m2_ibex_fst_provider_checkpoint.md`: one real conversion passed 12 tests at `c8aa81a` before the bounded saved-VCD read edit, and the final code passed the pure controls (91 passed, 7 converter cases deselected) without rerunning the real path. This checkpoint adds the final code's first end-to-end public provider pass. `M2-OBS` remains Open, with 21 fixed IDs and 17 unresolved License mains.

## Document checks

Only this new document was checked; no production, test, fixture, ledger or checklist file was touched.

```sh
git add docs/m2_ibex_final_provider_replay_checkpoint.md
git diff --cached --check -- docs/m2_ibex_final_provider_replay_checkpoint.md
```

The diff check passed with no whitespace errors; Markdown has no separate compile step.
