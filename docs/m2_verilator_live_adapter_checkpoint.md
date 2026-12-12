# M2-OBS Verilator live-adapter checkpoint

This bounded, opt-in check made **one Verilator compile and one Cocotb run** on the reviewed parity fixture. The Cocotb XML reports one passing case, and all six live adapter candidates matched the expected ReadOnly observations. The outer pytest case **failed at the first artifact pin discrepancy**: the same-run FST was 679 bytes, but its SHA-256 was `aee93b8170b9385775831145917a12fa4a3263cbb8351386055129025192dff7`, instead of the accepted `150f3c945a6b3bcaeecdba1bd842ec31956128e2f683cd07f9ce30981977e308`. Under the task's byte-identity rule, this is a changed fixture, so the same-run FST reader, converted VCD pin, and settled-only phase rejection were **not evaluated**. `M2-OBS` remains Open with its frozen 21 IDs.

## Commands and artifacts

```sh
PYTHONDONTWRITEBYTECODE=1 /tmp/hdl4b-cocotb-2.1/bin/python -m pytest -q tests/test_m2_live_candidate_adapter.py -k 'not pinned_ghdl_live_adapter'
M2_VERILATOR_ADAPTER=1 PYTHONDONTWRITEBYTECODE=1 /tmp/hdl4b-cocotb-2.1/bin/python -m pytest -q -s tests/test_m2_verilator_live_adapter.py --basetemp=/tmp/m2-verilator-live-adapter-run
```

The pure regression was **15 passed, 1 deselected**. The opt-in pytest case failed in 10.54 seconds after a 10.202-second simulator subprocess, below the 90-second outer timeout. Its disposable report, XML and log are:

```text
/tmp/m2-verilator-live-adapter-run/test_pinned_verilator_live_ada0/checkpoint.json
/tmp/m2-verilator-live-adapter-run/test_pinned_verilator_live_ada0/verilator/scratch/cocotb.xml
/tmp/m2-verilator-live-adapter-run/test_pinned_verilator_live_ada0/verilator/scratch/run.log
```

The effective `make` command was:

```text
make -f /tmp/m2-verilator-live-adapter-run/test_pinned_verilator_live_ada0/verilator/scratch/Makefile regression SIM_ARGS=--trace COCOTB_HDL_TIMEUNIT=1ns COCOTB_HDL_TIMEPRECISION=1ps COCOTB_RESULTS_FILE=/tmp/m2-verilator-live-adapter-run/test_pinned_verilator_live_ada0/verilator/scratch/cocotb.xml
```

The launcher's exact compile argv, stored as an argument array in the report, was:

```text
verilator -cc --exe -Mdir sim_build --top-module processorci_top +1800-2017ext+.sv -Wno-fatal -Wno-lint --trace --trace-structs --trace-underscore -DSIMULATION --trace-fst --timescale 1ns/1ps --vpi --public-flat-rw --prefix Vtop -o Vtop -LDFLAGS "-Wl,-rpath,/tmp/hdl4b-cocotb-2.1/lib/python3.13/site-packages/cocotb/libs -L/tmp/hdl4b-cocotb-2.1/lib/python3.13/site-packages/cocotb/libs -lcocotbvpi_verilator" /tmp/m2-verilator-live-adapter-run/test_pinned_verilator_live_ada0/verilator/parity_core.sv /tmp/m2-verilator-live-adapter-run/test_pinned_verilator_live_ada0/verilator/wrappers/internal/ahblite_to_wishbone.sv /tmp/m2-verilator-live-adapter-run/test_pinned_verilator_live_ada0/verilator/wrappers/internal/axi4lite_to_wishbone.sv /tmp/m2-verilator-live-adapter-run/test_pinned_verilator_live_ada0/verilator/wrappers/internal/axi4_to_wishbone.sv /tmp/m2-verilator-live-adapter-run/test_pinned_verilator_live_ada0/verilator/wrappers/parity_wrapper.sv /tmp/hdl4b-cocotb-2.1/lib/python3.13/site-packages/cocotb/share/lib/verilator/verilator.cpp
```

`/usr/bin/verilator --version` returned `Verilator 5.054 2026-11-01 rev v5.054`. Both `/tmp/hdl4b-cocotb-2.1/bin/cocotb-config --version` and the pinned Python's imported Cocotb reported `2.1.0`. The XML has one testcase, zero failures and zero errors. The simulator exited zero and logged `Initialized cocotb v2.1.0`.

| Input or artifact | SHA-256 | Size |
| --- | --- | ---: |
| Pinned SystemVerilog core | `c5ae5537ca8eebc339b1058ccc6719a87efe3c02a5c64b3d386e3b2fbd510baf` | — |
| Pinned SystemVerilog wrapper | `942c262e5d7090213f904edc7d6336669886969f3c1b62fb8cd7490a76cdc827` | — |
| Pinned neutral config | `01ca1e33fe490e178f4abb113d472509060f35df8f6185ac89894314c04bdff3` | — |
| Generated Makefile | `ed486d58b315bc6aff8e39a4566d5c6a44561395700461a7b9255094f03f8d33` | — |
| New Cocotb module | `798eebee231a476952dd67cb09d9983c5b137873397452da136415c32e3fd714` | — |
| Reviewed binding payload | `bbbf53f0581f07caaf624129a3443321094301e66ee2d41aa75bb8bdc516987f` | — |
| Same-run FST, actual | `aee93b8170b9385775831145917a12fa4a3263cbb8351386055129025192dff7` | 679 bytes |
| Same-run FST, accepted pin | `150f3c945a6b3bcaeecdba1bd842ec31956128e2f683cd07f9ce30981977e308` | 679 bytes |
| Accepted converted VCD pin, unchecked this run | `0e8a436ffba406b279978ebd20380c2cc3cd6a825d91f117cc99c33bb8b28680` | — |

## Live evidence and limit

The test obtained its three bindings through the reviewed fixture provenance helper from `9e1cb22`, which checked the source and wrapper digests, accepted `9f5bbb2` live excerpt, exact paths and indices, and FST declaration identities `-`, `.`, `/`. It passed the source digest, live paths, trace paths and IDs, and `[0, 1]` array range into Cocotb. The adapter's built-in `ReadOnly()` trigger yielded these candidates; no callback was injected.

| Live path suffix | Index | 5,000 ps bits | 15,000 ps bits |
| --- | ---: | --- | --- |
| `u_core.internal_word` | — | `00000000` | `10100011` |
| `u_core.words[0]` | 0 | `00000000` | `10100011` |
| `u_core.words[1]` | 1 | `01010101` | `01011100` |

All candidates reported source `live`, phase `ReadOnly`, `phase_verified=True`, exact source digest, exact full live path, requested time, width eight and selected bits. Cocotb checked the array range `[0, 1]`, top ports and expected stimuli at both times. `select_observation` chose `live` for all six and returned known mask `11111111`. The saved report contains each complete candidate.

This one fixture exercises Verilator 5.054 visibility and the post-review ReadOnly guard. The FST digest discrepancy prevents a same-run waveform parity conclusion. The run does not establish general generated-wrapper binding, alias identity, waveform delta/ReadOnly equivalence, NVC, unknown-state FST support, transition queries, module consumer wiring, or a default format.

## Supervisor saved-trace review

The actual FST and accepted FST are both 679 bytes, with distinct raw
SHA-256 values recorded above. The pinned `/usr/bin/fst2vcd` converted
both to 1,077-byte VCD streams. Their SHA-256 values are respectively
`32456b93a0920e6f27cd0f6f8f5c9a3dc54d5f3fc2cc8697f2ac740624a022b2`
and `0e8a436ffba406b279978ebd20380c2cc3cd6a825d91f117cc99c33bb8b28680`.
A complete-stream diff found only the `$date` line. After removing the
complete `$date` block for diagnosis, each VCD hashes to
`63deda200c5e81a79e1676d475b33b95430184c38dd3a3ace0d4eaddd4dbce12`.
This explains the byte difference; it does not relax the worker's exact
pin or turn its failed outer pytest into a pass.

Using the **actual** FST and converted-VCD hashes as caller pins, a
read-only invocation of the existing bounded FST reader selected six
settled values at 5,000 and 15,000 ps with all-known masks. They matched
the table above. This is a saved-artifact diagnostic only; no simulator
was rerun, the test's pin assertion still fails, and waveform `ReadOnly`
phase parity remains unproved. A later finite check may formalize a
date-insensitive semantic comparison while retaining both raw hashes.
