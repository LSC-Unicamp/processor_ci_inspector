# F03x checked Wrapper artifact identity for HDL-3C

Date: 2026-12-10. Disposition: **accepted byte-identity checkpoint, not full HDL-3C or CFG-02 acceptance**.

Wrapper accepted the opt-in public `--f03x-checked-binding` consumer in `0f7fcd3`, recorded the successful promotion in `7d61d91`, pinned the 17 critical rows in `c256635`, and clarified the interim flag in `02c60e4`. The retained successful generation ran from Wrapper revision `b6ea346`:

```sh
python main.py -c /tmp/f03x-checked-binding-job-5fcc456e/config -p F03x \
  -P /home/gabcro/Code/Processor_CI/RV-Bench/cores/F03x \
  -o /tmp/f03x-checked-binding-job-5fcc456e/output \
  --vhdl-overlay /home/gabcro/Code/Processor_CI/RV-Bench/overlay/F03x/wrappers/F03x.vhd \
  --ghdl-omit-verilator-latches --ghdl-pipelined-wishbone-generic \
  --f03x-checked-binding
```

The temporary config copy has SHA-256 `35a38a22094b2b1afae40c0203d4d2bb8cdce721ffe8f63e416e5163f8ec436f`, identical to the pinned authored config. Its relative patch symlink resolves to the pinned RV-Bench patch, SHA-256 `4298791209a68b4aa4b2287d4b37c827a44eb690cfcdd4b2d833736c643f52cf`. Wrapper's public path checked 40 core ports, four generic defaults, selected source/config hashes and the reviewed `PIPELINED_WISHBONE=true` translation before promoting the wrapper.

The supervisor independently ran:

```sh
sha256sum /tmp/f03x-checked-binding-job-5fcc456e/output/F03x.vhd \
  /tmp/f03x-ghdl-diagnostic-review-run/test_f03x_ghdl_diagnostic0/F03x.vhd \
  /home/gabcro/Code/Processor_CI/RV-Bench/overlay/F03x/wrappers/F03x.vhd
cmp -s /tmp/f03x-checked-binding-job-5fcc456e/output/F03x.vhd \
  /tmp/f03x-ghdl-diagnostic-review-run/test_f03x_ghdl_diagnostic0/F03x.vhd
```

All three files have SHA-256 `a7c6dec66126748d8a3a04d40edb3768ff78ac998d38037cd25f9f298a71a575`, and `cmp` returned zero. The Inspector GHDL test copied that historical overlay into its disposable build, so its already completed version-clean invocation exercised **the exact bytes** promoted by the accepted public checked path:

```sh
RUN_F03X_GHDL_DIAGNOSTIC=1 PYTHONDONTWRITEBYTECODE=1 \
  PATH=/tmp/f03x-ghdl-venv/bin:$PATH \
  /tmp/f03x-ghdl-venv/bin/python -m pytest -q -s \
  tests/test_f03x_ghdl_diagnostic.py \
  --basetemp=/tmp/f03x-ghdl-diagnostic-review-run
```

That run passed 1/1 under GHDL 6.0.0/Cocotb 2.1.0, with independent oracle `ab1d826`: served `0x00/00500593` and `0x10/02b02e23`, registered wrapper response, store and backing readback `0x3c=5`, then a distinct `0x14/00000013` fetch. This byte-identity proof avoids a redundant simulator build; it does **not** show a general neutral checked-binding artifact interface, authored-config equality, architectural retirement, or supported characterization. The first NVC invocation `ebc8f88` stopped at elaboration under `--preserve-case`; the bounded case-folding retry `ebfc3dc` passed the same independent oracle on these checked-identical bytes. Both remain diagnostic projections under open HDL-3C.
