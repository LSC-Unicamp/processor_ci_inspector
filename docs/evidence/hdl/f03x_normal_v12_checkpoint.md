# F03x normal core-config/v1 1.2.0 checkpoint

Date: 2026-12-10. Disposition: **normal GHDL/Cocotb execution completed; characterization partial; HDL-3C remains open**. This is one bounded normal `src/main.py` attempt from Inspector `ba9eb33`, not the standalone `f03x_probe` diagnostic.

## Pinned input and command

The opt-in [test](../../../tests/test_f03x_normal_v12.py) checked the nested F03x source revision `c8d82f8b97530aabd5bd11cbb5dc4f0a9dee8a81`, original config SHA-256 `35a38a22094b2b1afae40c0203d4d2bb8cdce721ffe8f63e416e5163f8ec436f`, patch `4298791209a68b4aa4b2287d4b37c827a44eb690cfcdd4b2d833736c643f52cf`, independent image `5adad510333a71b8b538f440db4f082579a40e8b06e678910994e4571344d5ec`, and all nine original source hashes against the accepted handoff. It applied the pinned patch only in the disposable `prepared/F03x` copy and checked all patched hashes. The private `wrappers/F03x.vhd` is copied from the accepted checked-produced artifact and hashes to `a7c6dec66126748d8a3a04d40edb3768ff78ac998d38037cd25f9f298a71a575`. The test also checked every image word against the independent `ab1d826` oracle. The original source was not modified.

The private document is `core-config/v1` schema `1.2.0`, contains the authored nine VHDL files **in order** in `work`, selects core top `klessydra_f0_3th_core`, and sets `integration.wrapper.vhdl_generics.PIPELINED_WISHBONE=true`. It does not put the selection in `design.vhdl_generics`. Its GHDL projection is `--std=08 -frelaxed -Wno-hide -fsynopsys`. This **drifts from the authored NVC** selection, which has `--latches` and `-DPIPELINED_WISHBONE`; the wrapper-local typed generic is the reviewed translation, not authored-config equality. Contract decision `4802dbb` and implementation `bc0f3a5` define this separate locus.

The single invocation used `/tmp/processorci-inspector-cocotb-2.1/bin/python` with GHDL **6.0.0** and Cocotb **2.1.0**:

```sh
RUN_F03X_NORMAL_V12=1 PYTHONDONTWRITEBYTECODE=1 \
  PATH=/tmp/processorci-inspector-cocotb-2.1/bin:$PATH \
  /tmp/processorci-inspector-cocotb-2.1/bin/python -m pytest -q -s \
  tests/test_f03x_normal_v12.py --basetemp=/tmp/f03x-normal-v12-attempt
```

The expanded `src/main.py --input-format neutral --single-processor F03x` argv is saved in `cli_argv.json`. Its execution limits were `--core-timeout 150`, `--core-idle-timeout 60`, with a 175-second external subprocess cap. Pytest returned **1 passed in 2.00 seconds**; the CLI returned **0**. Only one CLI invocation and one GHDL build were made.

Artifacts are under `/tmp/f03x-normal-v12-attempt/test_f03x_normal_v12_one_attem0/`: `F03x.json`, `cli_argv.json`, `cli_exit.json`, `cli_stdout.log`, `cli_stderr.log`, `frontend_invocations.json`, `output/F03x/F03x_labels.json`, and `csv_comparison.json`. The Inspector temporary build directory was removed by the normal CLI, so its generated Makefile and Cocotb results XML are no longer available. The stdout retains the Makefile build and simulation commands; the report retains actual frontend argv. The checked wrapper's private copy and SHA remain available. The normal report does not carry that wrapper SHA.

## Observed boundary

The normal route emitted a static report, generated and ran a Makefile, analyzed all nine VHDL files in selected order, then analyzed/elaborated `processorci_top`. The report records 13 actual GHDL frontend invocations: version, nine source analyses, wrapper import, elaboration, and run. The final `ghdl -r` argv contains `-gPIPELINED_WISHBONE=true`. The normal fixed module was `cocotb_labeler`, initialized under Cocotb 2.1.0; its one test passed at 20510 ns. The report says `simulation.state=completed` and `phase=simulation`.

Characterization is **partial**. The report's `analysis.reason` is `No visible register-file candidate was found`, with cycle, forwarding, and branch-prediction probes unavailable. The log also says the dynamic register-file write program did not complete because loop PC `0x0000002c` was not reached within 2000 cycles. There are no GPR, datapath, or superscalar measurements in the labels report. `main_hdl=VHDL` and top-declaration evidence are static. `main_license=null` and `license_status=undetected` are static observations for this prepared source, not a License corpus conclusion.

The normal run **does not independently demonstrate** the `ab1d826` served-fetch pairs (`0x00/00500593`, `0x10/02b02e23`), a registered instruction response, a qualified store/readback at `0x3c=5`, or later `0x14` progress. The normal `cocotb_labeler` log contains no `FETCH_OFFER`, `STORE_EFFECT`, or `DIAGNOSTIC_PASS` evidence. The separate accepted Wrapper data timing response records edge-17 grant, five ACK-low nonresponses, one registered edge-22 ACK response, and later `0x14` fetch; those are Wrapper observations, **not** this Inspector program result. Prior standalone GHDL/NVC diagnostics also remain separate.

## Reference CSV and next boundary

Read-only `python scripts/compare_reference_csv.py --reports-dir /tmp/f03x-normal-v12-attempt/test_f03x_normal_v12_one_attem0/output --configs F03x --json-report /tmp/f03x-normal-v12-attempt/test_f03x_normal_v12_one_attem0/csv_comparison.json` found **1/1 report, one match, zero discrepancies, three unavailable, seven unreviewed**. The match is static `hdl=VHDL`. `xlen=32`, `datapath_organization=pipelined`, and `superscalar=false` are unavailable because the normal report has no resolved dynamic values. `gpr_layout`, `gpr_register_count`, `regfile_write_topology`, `temporal_pipeline_depth`, `forwarding_present`, `forwarding_types`, and `isa_claim` have empty reference cells and are unreviewed. Reference `license=N/A` is `not_applicable`, not an equality claim.

The prior 1.1 wrapper-local generic build-plan blocker is cleared by the accepted 1.2 route. The smallest follow-up for normal characterization is to investigate the fixed `cocotb_labeler` register-file visibility and 2000-cycle loop-PC program on this pinned core, then decide how the independent external program oracle can be demonstrated on the normal route without changing its fixed module. No shared production code was changed here. HDL-3C remains open for that normal oracle, full characterization, general checked Wrapper binding and CFG-02 equality, authored NVC projection equality, and architectural retirement.

Supervisor review tightened the opt-in fixture's post-run assertions to pin the observed CLI exit, Cocotb pass summary, exact ordered source analyses, selected wrapper generic in run argv, and partial characterization fields. Those assertions were checked against the saved artifacts above without starting a second simulator build.
