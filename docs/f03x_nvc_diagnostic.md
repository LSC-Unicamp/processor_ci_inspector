# F03x pinned NVC real-core diagnostic

Date: 2026-12-10. Disposition: **unsupported frontend invocation at elaboration; HDL-3C open**. One bounded native NVC attempt was made against the same independent oracle as the accepted GHDL diagnostic. It reached analysis of all nine core files and the historical wrapper, then failed during elaboration before Cocotb loaded. There is no NVC workload observation, XML, result, or supported characterization claim.

## Pins and flag audit before build

The opt-in test asserted RV-Bench revision `bc479527debe00bee704f16a86b2ae739114adad`, clean nested F03x revision `c8d82f8b97530aabd5bd11cbb5dc4f0a9dee8a81`, config SHA-256 `35a38a22094b2b1afae40c0203d4d2bb8cdce721ffe8f63e416e5163f8ec436f`, patch SHA-256 `4298791209a68b4aa4b2287d4b37c827a44eb690cfcdd4b2d833736c643f52cf`, historical overlay SHA-256 `a7c6dec66126748d8a3a04d40edb3768ff78ac998d38037cd25f9f298a71a575`, image SHA-256 `5adad510333a71b8b538f440db4f082579a40e8b06e678910994e4571344d5ec`, and the accepted Wrapper `18082a6` timing handoff file SHA-256 `3d03a28d0a3763df72580cae4ec60275bad7fbc9b18378aa5eef4f184bf636a6`. It asserted the handoff's ordered nine-source list and each original source hash, applied the pinned patch only in a disposable copy, and checked every patched source hash. All selected files and the wrapper were compiled into `work` in the accepted order. The oracle was the unchanged `tests/fixtures/f03x_hdl3c_oracle.json` from `ab1d826`, with the exact eight-word image and required fetch, store/readback, and later distinct-fetch checks.

Authored config selects `inspector_simulator=nvc`, VHDL `08`, flags `-frelaxed -Wno-hide -fsynopsys --latches`, and simulation flag `-DPIPELINED_WISHBONE`. The reviewed bounded NVC projection was:

| Authored setting | NVC invocation | Scope and equality limit |
| --- | --- | --- |
| VHDL `08` | `--std=2008` | Same language revision. |
| `-frelaxed` | `--relaxed` at analysis | NVC's documented relaxed rule switch. It need not affect execution. |
| `-Wno-hide` | Omitted | GHDL warning suppression only; NVC has no corresponding warning class. Diagnostic output may differ. |
| `-fsynopsys` | Omitted | The nine selected sources and overlay import IEEE `std_logic_1164`, `std_logic_misc`, `numeric_std`, plus `std.textio` and local packages; they do not import Synopsys `std_logic_arith`, `std_logic_unsigned`, or `std_logic_signed`, or use `conv_*`. This does not assert equivalence for unselected source. |
| `--latches` | Omitted | Already reviewed as a deliberate omission in the accepted GHDL diagnostic. No NVC counterpart was claimed; latch treatment and authored config equality remain unproven. |
| `-DPIPELINED_WISHBONE` | `-gPIPELINED_WISHBONE=true` at elaboration | Accepted overlay declares the boolean generic, defaults it to false, and selects registered ACK/data processes when true. The accepted Wrapper handoff records this translation. This is an overlay behavior projection, not literal command-line equality. |

NVC 1.23.1 and Cocotb 2.1.0 were pinned. Cocotb's NVC makefile adds `--preserve-case` to analysis for this NVC version; this additional frontend setting proved material in the attempt below. It was captured in the expanded command log and is not an authored F03x flag.

## Single attempt and result

Command:

```sh
RUN_F03X_NVC_DIAGNOSTIC=1 PYTHONDONTWRITEBYTECODE=1 \
  PATH=/tmp/inspector-hdl3a-cocotb-210/bin:$PATH \
  /tmp/inspector-hdl3a-cocotb-210/bin/python -m pytest -q -s \
  tests/test_f03x_nvc_diagnostic.py \
  --basetemp=/tmp/f03x-nvc-diagnostic-run
```

Result: `1 failed in 0.78s`. Artifacts are in `/tmp/f03x-nvc-diagnostic-run/test_f03x_nvc_diagnostic0/`: `Makefile`, `argv.json`, `attempt.log`, the private patched `source/`, and the copied wrapper. The log contains the expanded `/usr/bin/nvc` analysis, elaboration and run argv. No `cocotb.xml` exists because elaboration stopped first. The effective make command used `-j1` and a 180-second wall timeout; the adapted probe had a 300 post-reset-cycle bound but never started.

NVC's first fatal diagnostic was `no suitable architecture for WORK.PROGRAM_COUNTER` at `STR-Klessydra_top.vhd:178`. In the pinned source, `RTL-Program_Counter_unit_TMR.vhd:18` declares `entity Program_Counter`, while line 60 says `architecture PC of Program_counter`. With `--preserve-case` in the captured analysis argv, the spelling difference is relevant to binding. This establishes a concrete incompatibility of this Cocotb/NVC invocation with the pinned source, not a general claim that NVC could never elaborate it. No source was edited and no second build was attempted.

The historical overlay remains test-only. Even a future successful NVC observation would leave production consumption of the accepted checked-binding manifest and supported Inspector characterization open under HDL-3C.
