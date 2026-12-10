# F03x NORMAL neutral CLI checkpoint

Date: 2026-12-10. Result: **static characterization reached; production simulation unavailable; HDL-3C remains open**.

The opt-in [test](../tests/test_f03x_neutral_cli.py) audited the accepted Wrapper handoff, authored RV-Bench config and patch, and the independent `ab1d826` image oracle before invoking `src/main.py`. The nested source was clean at `c8d82f8b97530aabd5bd11cbb5dc4f0a9dee8a81`. Config SHA-256 was `35a38a22094b2b1afae40c0203d4d2bb8cdce721ffe8f63e416e5163f8ec436f`, patch `4298791209a68b4aa4b2287d4b37c827a44eb690cfcdd4b2d833736c643f52cf`, checked-produced Wrapper `F03x.vhd` and historical overlay both `a7c6dec66126748d8a3a04d40edb3768ff78ac998d38037cd25f9f298a71a575`, and image `5adad510333a71b8b538f440db4f082579a40e8b06e678910994e4571344d5ec`. All nine authored source hashes and post-patch hashes matched the handoff. The patch was applied only to `/tmp/f03x-neutral-cli-normal-final/test_f03x_normal_neutral_cli_b0/prepared/F03x`; checked Wrapper bytes were copied into its separate `wrappers/F03x.vhd`. Source membership and order remained the authored nine files, all in `work`. No upstream source was changed.

## Explicit input and run

The private `F03x.json` is `core-config/v1` schema `1.1.0`, pins the source revision, selects the nine ordered files and `klessydra_f0_3th_core`, and specifies GHDL flags `--std=08 -frelaxed -Wno-hide -fsynopsys`. Its private catalog selects boolean `PIPELINED_WISHBONE=true` as a `vhdl_generic` target; this is an explicit request that the existing Inspector route rejects. The wrapper declares that generic on `processorci_top`, defaults it to `false`, and uses it for local registered response logic. It does **not** forward the generic to the core. The current route requires direct forwarding, so this schema/catalog representation does not establish an honest supported wrapper-local binding. Removing the selection would compile the wrong timing variant. No private schema field or test-only Cocotb module was injected.

The authored F03x config selects **NVC**, `08`, `-frelaxed -Wno-hide -fsynopsys --latches`, and `-DPIPELINED_WISHBONE`. This diagnostic selected **GHDL 6.0.0** and projected `08` literally as `--std=08`, retained the three GHDL flags, omitted `--latches`, and attempted to translate the define into the reviewed boolean generic. Those are deliberate deviations from authored config equality. Cocotb **2.1.0** was available on the selected Python path. A normal production Makefile, if created, would select the fixed `cocotb_labeler` module; the standalone `f03x_probe` oracle is not the normal module. No Makefile was created in this attempt.

Invocation of the valid attempt (the test's `cli_argv.json` has the exact expanded argv):

```sh
RUN_F03X_NEUTRAL_CLI=1 PYTHONDONTWRITEBYTECODE=1 \
  PATH=/tmp/processorci-inspector-cocotb-2.1/bin:$PATH \
  /tmp/processorci-inspector-cocotb-2.1/bin/python -m pytest -q -s \
  tests/test_f03x_neutral_cli.py --basetemp=/tmp/f03x-neutral-cli-normal-final
# 1 passed in 0.21s; the expected CLI exit code was 1
```

The test ran `src/main.py --input-format neutral --single-processor F03x` with the private `--dir`, `--config`, `--output`, `--top`, `--catalog`, `--frontend ghdl`, `--source-revision c8d82f8b97530aabd5bd11cbb5dc4f0a9dee8a81`, `--core-timeout 180`, and `--core-idle-timeout 180`. The subprocess had an external 180-second wall limit. Private artifacts are in `/tmp/f03x-neutral-cli-normal-final/test_f03x_normal_neutral_cli_b0/`: `F03x.json`, `catalog.json`, `cli_argv.json`, `cli.log`, and `output/F03x/F03x_labels.json`. Earlier launcher attempts in `/tmp/f03x-neutral-cli-normal-run` and `/tmp/f03x-neutral-cli-normal-reviewed` stopped during Python imports because those environments lacked contract or license dependencies; neither reached Inspector's report or a simulator. The final environment supplied those dependencies.

## Observation and comparison

The resolved job digest was `e5b80d392faa29337eb5138427da0582491d6ab7231f33661802c857fc18167f`. The normal CLI report says `simulation.state=failed`, `phase=build_plan`, frontend `/usr/bin/ghdl`, version `GHDL 6.0.0 (tarball) [Dunoon edition]`, and execution limits 180/180 seconds. Exact diagnostic: `wrapper .../wrappers/F03x.vhd does not directly forward selected VHDL generic 'PIPELINED_WISHBONE' to 'klessydra_f0_3th_core'`. `frontend_invocations=[]`; no analysis, elaboration, simulation, Cocotb XML, or normal Makefile exists. The `analysis` state is `partial`, and forwarding execution is `failed` with the same reason. GPR and datapath observations are unavailable.

Static `main_hdl=VHDL`, `hdl_status=detected`, `simulation_hdls=[VHDL]`, and `other_hdls=[]`. HDL evidence is the `klessydra_f0_3th_core` top declaration in `klessydra-f0-3th/STR-Klessydra_top.vhd`, source role `simulation_direct_rtl`. Static `main_license=null`, `license_status=undetected`, `other_licenses=[]`; license evidence scanned nine source headers (zero expressions), one README (zero entries), and the repository scope completely with no unreadable or unrecognized paths. These fields reflect the disposable patched source and this report; they do not assert an upstream license classification.

The applicable `F03x` row in the 202-row `references/expected_filters.csv` lists `hdl=VHDL`, which matches the static observation. Its `license=N/A` is an expectation string, while the report has null/undetected; no license equality is claimed. Its `xlen=32`, `datapath_organization=pipelined`, and `superscalar=false` cannot be compared because the normal run produced no dynamic characterization. Empty GPR, pipeline-depth, forwarding, and ISA columns are unreviewed, not expected measurements. The separate pinned GHDL/NVC diagnostics passed their independent bounded transaction oracle; that observation is not a normal `cocotb_labeler` pass.

The exact dependency is a contract/route decision for a wrapper-local VHDL generic and general consumption of the checked Wrapper binding as a typed artifact. The existing `vhdl_generic` selected value is projected into `design.vhdl_generics`, but `src/cocotb_makefile_creator.py` requires direct forwarding to the core. Changing that guard alone would broaden all generic selections without a reviewed locus distinction. This checkpoint makes no change to shared schema or `src/main.py`. The accepted opt-in Wrapper flag remains interim, and HDL-3C remains open.
