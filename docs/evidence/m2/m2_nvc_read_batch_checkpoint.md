# M2-OBS native NVC public `read_batch` checkpoint

The focused opt-in test `tests/test_m2_nvc_read_batch.py` passed on the pinned native NVC fixture. At 5,000 and 15,000 ps it called `await read_batch(dut, items)` once, with all four source-proved bindings. The reader's own `ReadOnly()` await produced four live candidates with `phase="ReadOnly"`, `phase_verified=True`, no reason, exact time/path/index, and width eight. This establishes only the fixture-specific NVC/Cocotb public phase path.

## Run and dependencies

- Command: `M2_NVC_READ_BATCH=1 python -m pytest -q -s tests/test_m2_nvc_read_batch.py -k native_nvc_public_read_batch --basetemp=/tmp/m2-nvc-read-batch-checkpoint`
- Make command: `make -j1 -f /tmp/m2-nvc-read-batch-checkpoint/test_native_nvc_public_read_ba0/fixture/scratch/Makefile regression 'SIM_ARGS=--format=fst --wave=trace.fst --dump-arrays=2' COCOTB_HDL_TIMEUNIT=1ns COCOTB_HDL_TIMEPRECISION=1ps COCOTB_RESULTS_FILE=/tmp/m2-nvc-read-batch-checkpoint/test_native_nvc_public_read_ba0/fixture/scratch/cocotb.xml`
- Outer run duration: 0.7612356560002809 s; return code 0; XML: one test, zero failures, zero errors, zero skipped.
- NVC: `nvc 1.23.1 (Using LLVM 23.1.5)`, `/usr/bin/nvc` SHA-256 `d3aa823ab66419f6a962c51a4a06f9e061f4800db104ff479ccd6d38e2567ea0`. Cocotb config and Python: 2.1.0 from `/tmp/hdl4b-cocotb-2.1`.
- Source SHA-256 `34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0`; wrapper `f6e9da8e0522937d504606e5273360d8b85b9ba11d5c7e6fee5608533fb15284`; neutral config `8f5ac0230bcca793d2b7994a1f2220bc762e1006178cb930ded0c6864d2e154a`; generated Makefile `806bef6019b6891bffa05bed60d1d82bea8f57db1c2b34f892c3aa9540c25aff`; generated Cocotb case `3b1a04bb43df5342406fe86f9a240f7742118904d12984f94eb410d142679af5`.
- The accepted binding excerpt is 2,502 bytes, SHA-256 `1a6480e75c4445e38f0fba01e9a89b0c5fb59e5187d012ff5440dfc2a184bdc3`; its committed FST is 498 bytes, SHA-256 `7f224614b67459ef52e18b42320362bb01c387c0a29e13cfaeb0010ceaa9f1ca`. One bounded conversion with `/usr/bin/fst2vcd` SHA-256 `727e1d46c9e0163a2e9fe393dfaab5b73f13915d98d433ffbfc3456ba678c622` yielded the accepted 877-byte VCD, SHA-256 `a9b48640aa7ade225f5132f5cc0e730957cd94d13032976f53b9f58ef6cbfd7b`. The new trace was not converted.
- New raw `trace.fst`: 504 bytes, SHA-256 `e2f551a18d17a0c28266c2963f78f2efd691fbbbc7c08b5831e8b172a7cd9340`. Run log SHA-256 `3432dbc6bdbff69ab3a9a5185f0b6632315951ed119b5386a8246ef36537adf4`; XML SHA-256 `0e2b75a7ec020a12cd0dbe72f0ac089f30d60166b6ae3f03e245923c4693a8d0`.
- The disposable [checkpoint JSON](/tmp/m2-nvc-read-batch-checkpoint/test_native_nvc_public_read_ba0/checkpoint.json) contains the exact command, argv, hashes, XML summary, ports, and full candidate records. The [run log](/tmp/m2-nvc-read-batch-checkpoint/test_native_nvc_public_read_ba0/fixture/scratch/run.log) and [XML](/tmp/m2-nvc-read-batch-checkpoint/test_native_nvc_public_read_ba0/fixture/scratch/cocotb.xml) remain in the same scratch tree.

Effective NVC argv, in order (the initial `--version` is Makefile detection):

```text
--version
--std=2008 --work=work:sim_build/work -L sim_build -a /tmp/m2-nvc-read-batch-checkpoint/test_native_nvc_public_read_ba0/fixture/parity_core.vhd --preserve-case
--std=2008 --work=work:sim_build/work -L sim_build -a /tmp/m2-nvc-read-batch-checkpoint/test_native_nvc_public_read_ba0/fixture/wrappers/parity_wrapper.vhdl --preserve-case
--std=2008 --work=work:sim_build/work -L sim_build -e processorci_top --no-save -r --load /tmp/hdl4b-cocotb-2.1/lib/python3.13/site-packages/cocotb/libs/libcocotbvhpi_nvc.so --format=fst --wave=trace.fst --dump-arrays=2
```

## Exact live candidates

Every row below had `source=live`, `source_digest=34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0`, `reason=null`, `phase=ReadOnly`, `phase_verified=true`, `visible=true`, and `width=8`. Array range was `[0, 1]` at both checkpoints. Values in the bits column are exact eight-character strings.

| Time (ps) | Field | Observed path | Index | Bits | Known mask |
| ---: | --- | --- | ---: | --- | --- |
| 5000 | `internal_word` | `processorci_top.u_core.internal_word` | null | `00000000` | `11111111` |
| 5000 | `words[0]` | `processorci_top.u_core.words[0]` | 0 | `00000000` | `11111111` |
| 5000 | `words[1]` | `processorci_top.u_core.words[1]` | 1 | `01010101` | `11111111` |
| 5000 | `sentinel` | `processorci_top.u_core.sentinel` | null | `UUUUUUUU` | `00000000` |
| 15000 | `internal_word` | `processorci_top.u_core.internal_word` | null | `10100011` | `11111111` |
| 15000 | `words[0]` | `processorci_top.u_core.words[0]` | 0 | `10100011` | `11111111` |
| 15000 | `words[1]` | `processorci_top.u_core.words[1]` | 1 | `01011100` | `11111111` |
| 15000 | `sentinel` | `processorci_top.u_core.sentinel` | null | `UUUUUUUU` | `00000000` |

At 5,000 ps the separate wrapper ports were `sys_clk=1`, `sys_rst=1`, `data_in=00000000`, `data_out=00000000`. At 15,000 ps they were `1`, `0`, `10100011`, and `10100011`. `select_observation` selected `live` for each exact request and binding. A candidate marked `settled-at-timestamp`, even with the same bits and source-proved waveform identity, was rejected with `phase_mismatch` for each `ReadOnly` request. This is a contract distinction; it says nothing about waveform delta timing.

The nine pure controls passed: failed and absent `ReadOnly` triggers yielded `phase_unverified`; wrong time `time_mismatch`; stale source digest `source_mismatch`; wrong live path `path_mismatch`; wrong index `index_mismatch`; wrong range `array_range_mismatch`; wrong width `width_mismatch`; and missing handle `missing_handle`. Each returned no candidate. The earlier adapter and provenance tests cover the broader failure matrix.

General generated-wrapper binding, waveform `ReadOnly` and alias semantics, the NVC FST reader, consumers, and default format remain open under `M2-OBS`. The accepted GNU body-only null policy and 21 IDs are unchanged.
