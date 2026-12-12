# M2-OBS native NVC FST feasibility checkpoint

One opt-in run of `tests/test_m2_nvc_fst_feasibility.py` used the accepted parity VHDL core, wrapper, and neutral config. The run returned 0 in 0.802 seconds; Cocotb 2.1.0 reported one test, zero failures, zero errors, and zero skips. Its `ReadOnly` assertions checked the top ports at 5,000 and 15,000 ps. The same run produced one nonempty native FST. No second simulator run or other frontend build was used.

## Pins and capture

The pre-run banner was `nvc 1.23.1 (Using LLVM 23.1.5)`; both `cocotb-config` and Python reported 2.1.0 from `/tmp/hdl4b-cocotb-2.1`. The checked SHA-256 values were:

| Item | SHA-256 |
| --- | --- |
| `/usr/bin/nvc` | `d3aa823ab66419f6a962c51a4a06f9e061f4800db104ff479ccd6d38e2567ea0` |
| `/usr/bin/fst2vcd` | `727e1d46c9e0163a2e9fe393dfaab5b73f13915d98d433ffbfc3456ba678c622` |
| `parity_core.vhd` | `34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0` |
| `parity_wrapper.vhdl` | `f6e9da8e0522937d504606e5273360d8b85b9ba11d5c7e6fee5608533fb15284` |
| `parity.json` | `8f5ac0230bcca793d2b7994a1f2220bc762e1006178cb930ded0c6864d2e154a` |
| generated `Makefile` | `d90185d8f734948e5ecdf10600640d3d3be766f01eba97b545cf548be533d3a6` |
| Cocotb case | `60156f350de847feb1726939987a570c5f7936669d3819ff1ce6ad7e022603d7` |
| run log | `0d23fd9f4e2a9d1450c9afce6fa10296c03523831afab04aa56f87af88c8bc71` |
| Cocotb XML | `099a3605d7254646e9412500a0f4f9338cf80a3de4aa3e14de98b827e9b12e01` |

The command was `M2_NVC_FST=1 /tmp/hdl4b-cocotb-2.1/bin/python -m pytest -q -s tests/test_m2_nvc_fst_feasibility.py --basetemp=/tmp/m2-nvc-fst-feasibility`. The generated neutral Makefile was run with `make -j1 -f <scratch>/Makefile regression 'SIM_ARGS=--format=fst --wave=trace.fst --dump-arrays=2' COCOTB_HDL_TIMEUNIT=1ns COCOTB_HDL_TIMEPRECISION=1ps COCOTB_RESULTS_FILE=<scratch>/cocotb.xml`, under a 90-second outer timeout.

The captured NVC argv show ordered core and wrapper analyses with `--std=2008 --work=work:sim_build/work -L sim_build -a <source> --preserve-case`. The final argv has `-e processorci_top --no-save -r --load /tmp/hdl4b-cocotb-2.1/lib/python3.13/site-packages/cocotb/libs/libcocotbvhpi_nvc.so --format=fst --wave=trace.fst --dump-arrays=2`. The flags occur after `-r`. The complete argv, Makefile, XML, log, raw trace and converted VCD are under `/tmp/m2-nvc-fst-feasibility/test_m2_nvc_fst_feasibility0/fixture/scratch/`; `checkpoint.json` records their locations and results.

The raw `trace.fst` had a final size of 492 bytes, SHA-256 `ceaf59ecd89a0a14f1cbab0f65412aa2b9bd38652afdde77c2d3fe3ed064cdc3`. Peak size was not measured. The saved `checkpoint.json` incorrectly repeats the final size as `peak_bytes`; reviewer correction makes that field null in future runs. The saved report is preserved unchanged. Pinned `/usr/bin/fst2vcd <scratch>/trace.fst` completed in 0.0025 seconds under a five-second timeout and 8 MB file cap. Its VCD was 877 bytes, SHA-256 `91b0ebb2eaaa9cd3ecb3c7ab3fbbdf546fcd039b19baa5437015efe07aabacfe`. The declared timescale is `1fs`, so 5,000 and 15,000 ps correspond to VCD ticks 5,000,000 and 15,000,000.

## Exact converted declarations and values

All vector ranges below are part of the VCD reference name. The VCD `$var` declarations have no separate range token.

| Path | ID | Width | 5,000 ps | 15,000 ps | Assessment |
| --- | --- | ---: | --- | --- | --- |
| `processorci_top.sys_clk` | `!` | 1 | `1` | `1` | Shared ID with `u_core.clk`; unresolved independently |
| `processorci_top.sys_rst` | `"` | 1 | `1` | `0` | Shared ID with `u_core.rst`; unresolved independently |
| `processorci_top.data_in[7:0]` | `#` | 8 | `00000000` | `10100011` | Shared ID with `u_core.data_in[7:0]`; unresolved independently |
| `processorci_top.data_out[7:0]` | `$` | 8 | `00000000` | `10100011` | Resolved, matches fixture |
| `processorci_top.u_core.clk` | `!` | 1 | `1` | `1` | Shared ID |
| `processorci_top.u_core.rst` | `"` | 1 | `1` | `0` | Shared ID |
| `processorci_top.u_core.data_in[7:0]` | `#` | 8 | `00000000` | `10100011` | Shared ID |
| `processorci_top.u_core.data_out[7:0]` | `%` | 8 | `00000000` | `10100011` | Declared and visible |
| `processorci_top.u_core.internal_word[7:0]` | `&` | 8 | `00000000` | `10100011` | Resolved, matches fixture |
| `processorci_top.u_core.words[0][7:0]` | `'` | 8 | `00000000` | `10100011` | Resolved, matches fixture |
| `processorci_top.u_core.words[1][7:0]` | `(` | 8 | `01010101` | `01011100` | Resolved, matches fixture |
| `processorci_top.u_core.sentinel[7:0]` | `)` | 8 | `UUUUUUUU` | `UUUUUUUU` | Unknown state visible; unresolved as two-state bits |

The VCD directly declares two distinct array element paths and IDs for `words[0]` and `words[1]`; both values match the fixture at both sample times. Its `sentinel` has a distinct ID and an eight-character `U` value from time zero through both samples. This establishes unknown-state representation in this converted native NVC waveform, not support in Inspector's existing two-state FST reader. The duplicate input IDs are recorded as an ambiguity; equal bits are not used to infer a source-to-live binding or alias rule.

The pure negative controls returned distinct unresolved reasons for missing path, duplicate path, duplicate ID, changed ID, conflicting timestamp, unsupported or conflicting timescale, missing value, malformed bits, and unknown bits. The focused pure test passed. This checkpoint does not establish waveform `ReadOnly` or delta equivalence, general arrays, general aliases, consumer wiring, or a default format. `M2-OBS` remains Open.
