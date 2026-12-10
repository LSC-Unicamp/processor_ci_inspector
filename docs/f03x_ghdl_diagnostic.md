# F03x pinned GHDL transaction diagnostic

Date: 2026-12-10. Classification: **successful bounded pinned-overlay diagnostic; full HDL-3C open**. The initial run was partial/harness error: its Cocotb regression XML contained one passing testcase, but the simulator loaded Cocotb **2.0.1**, not the required 2.1.0. The Python wrapper's XML assertion also read the `testsuites` root as though it held a `failures` attribute. Both harness defects were corrected in the committed opt-in test, and the supervisor ran one version-clean review attempt described below.

## Exact scope and pins

The source was RV-Bench `bc479527debe00bee704f16a86b2ae739114adad`, clean nested F03x `c8d82f8b97530aabd5bd11cbb5dc4f0a9dee8a81`. Before use, the test checked config SHA-256 `35a38a22094b2b1afae40c0203d4d2bb8cdce721ffe8f63e416e5163f8ec436f`, overlay `a7c6dec66126748d8a3a04d40edb3768ff78ac998d38037cd25f9f298a71a575`, patch `4298791209a68b4aa4b2287d4b37c827a44eb690cfcdd4b2d833736c643f52cf`, and memory image `5adad510333a71b8b538f440db4f082579a40e8b06e678910994e4571344d5ec`. It also verified all nine original source hashes and post-patch hashes against the accepted Wrapper handoff. The patch was applied only to a disposable source copy. The independent expectations came from `tests/fixtures/f03x_hdl3c_oracle.json`, not the Wrapper signature output.

The native projection uses the nine authored selected VHDL files in their authored order, `work`, `--std=08 -frelaxed -Wno-hide -fsynopsys`, the pinned historical `F03x.vhd` overlay, and `-gPIPELINED_WISHBONE=true`. It intentionally omits authored `--latches` and translates authored `-DPIPELINED_WISHBONE`. Authored config selects NVC, so this GHDL run is diagnostic drift, not exact config equality. It supplies no NVC success claim.

Initial command: `RUN_F03X_GHDL_DIAGNOSTIC=1 /tmp/f03x-ghdl-venv/bin/python -m pytest -q -s tests/test_f03x_ghdl_diagnostic.py --basetemp=/tmp/f03x-ghdl-diagnostic-run`. The test invoked `make -j1 -f /tmp/f03x-ghdl-diagnostic-run/test_f03x_ghdl_diagnostic0/Makefile regression COCOTB_RESULTS_FILE=/tmp/f03x-ghdl-diagnostic-run/test_f03x_ghdl_diagnostic0/cocotb.xml`, with a 180-second wall limit and 300 simulated post-reset cycles. Full expanded compile/run argv, source paths, simulator output, XML, and the generated makefile are retained in that private directory (`argv.json`, `attempt.log`, `cocotb.xml`, `Makefile`). The compile used one `ghdl -a` per selected file, then Cocotb's `ghdl -i`, `ghdl -m`, and `ghdl -r processorci_top` with `-gPIPELINED_WISHBONE=true`. No parallel build, CSV, or broad suite was run.

## Observations from the single attempt

The live log offered known active instruction requests at external adapted byte addresses `0x00` (`00500593`, n=0), `0x04` (NOP, n=3), `0x08` (NOP, n=6), `0x0c` (NOP, n=9), and `0x10` (`02b02e23`, n=12); each offer had a separately logged post-edge registered `core_ack_mux=1` and matching registered data. The external image index used `core_addr` after the overlay's raw-PC minus `0x80` adaptation. Immediate request/grant was not counted as a response. ACK was pulsed once per newly seen request tuple, not held continuously.

At n=14 the data port made a known write request with byte address `0x3c`, `sel=0xf`, data `5`. The model offered one data ACK, applied one masked write to its separate backing dictionary, read back `memory[0x3c] == 5`, and observed post-edge `data_mem_ack_mux=1`. The next logged instruction offer was at `0x10` again (n=15). The first probe counted this same-address offer as causal progress and stopped; that is insufficient to prove a subsequent fetch beyond the store. The corrected probe requires a later offered fetch at a **different** address. No such event was observed in this attempt because the probe had already stopped. It also did not directly observe the core's instruction retirement or post-store internal consumption state; the registered mux and later request are only bounded proxy evidence.

The simulator completed at 200 ns. XML: one `f03x_probe.diagnostic` testcase, no `<failure>` or `<error>` element. `make` returned 0, but pytest returned 1 because of the harness XML parser defect. More importantly, Cocotb's own banner says `Initialized cocotb v2.0.1`; the test was launched with a 2.1.0 Python executable, while the subprocess inherited a PATH pointing `cocotb-config` to 2.0.1. The corrected test prepends its Python environment's bin directory to PATH and checks the simulator banner; this correction has only syntax and diff checks, no second native attempt.

## Version-clean supervisor review attempt

The supervisor ran the committed corrected opt-in test once in a fresh private directory:

```sh
RUN_F03X_GHDL_DIAGNOSTIC=1 PYTHONDONTWRITEBYTECODE=1 \
  PATH=/tmp/f03x-ghdl-venv/bin:$PATH \
  /tmp/f03x-ghdl-venv/bin/python -m pytest -q -s \
  tests/test_f03x_ghdl_diagnostic.py \
  --basetemp=/tmp/f03x-ghdl-diagnostic-review-run
# 1 passed in 0.80s
```

`attempt.log` records `Initialized cocotb v2.1.0` from the pinned venv. The XML at
`/tmp/f03x-ghdl-diagnostic-review-run/test_f03x_ghdl_diagnostic0/cocotb.xml`
reports one test, zero failures and zero errors, with 210 ns simulated. The
trace shows offered `(0x00,00500593)` at n=0 and `(0x10,02b02e23)` at n=12,
each with matching registered wrapper ACK/data; a known store at n=14 wrote
`0x3c` with byte select `0xf` and data `5`, and the independent backing model
read back `5`. A distinct later `(0x14,00000013)` fetch offer and registered
word occurred at n=16. Thus the corrected diagnostic meets the independent
oracle's bounded external fetch, response, store effect/readback and causal
progress checks on this pinned overlay. It does not directly establish
architectural retirement or a general protocol contract.

The neutral Inspector can select an existing `processorci_top` overlay and
pass a reviewed VHDL generic, but its production route does not consume the
accepted checked-binding manifest as a typed artifact. That production gap,
ancillary/default bindings, the intentional GHDL projection drift, supported
Inspector characterization, and a separate pinned NVC real-core run remain
open under HDL-3C. The saved Wrapper signature smoke is not the evidence for
the successful diagnostic.
