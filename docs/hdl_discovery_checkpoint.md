# First static HDL checkpoint

`src/hdl_discovery.py` identifies the original HDL for a resolved direct-RTL
job only when exactly one selected source declares the configured top. It
recognizes Verilog/SystemVerilog modules and VHDL entities, honors neutral
language overrides, masks comments and strings, and retains an unresolved
result for absent or duplicate top declarations. Authored generator sources
remain unresolved until framework evidence is implemented; the language of
generated simulation RTL is not claimed as the original HDL.

The static-only command saves a compact HDL and License report without invoking
a simulator or overwriting an existing report:

```sh
python scripts/inspect_static.py \
  --config /path/to/neutral-core.json \
  --source-root /path/to/prepared-checkout \
  --source-revision REVISION \
  --frontend verilator --frontend-version VERSION \
  --reports-dir /path/to/static-results
python scripts/compare_reference_csv.py \
  --reports-dir /path/to/static-results --configs CORE_KEY
```

On the pinned published ibex v1.0 document and source revision
`19592a1fc7ba7e85427906cd4d86b8356b91a45d`, the detector found
`ibex_top` in `rtl/ibex_top.sv` and reported `SystemVerilog`. The 202-row CSV
evaluator reported **one HDL match, zero discrepancies, four unavailable
reviewed fields and seven unreviewed new fields** for this single static-only
report. It makes no license, XLEN, datapath, superscalar, simulation or
behavioral claim.

This is a bounded initial HDL result, not completion of the HDL subplan. It
does not yet classify Chisel/Scala, SpinalHDL, Bluespec or Python generators,
does not handle escaped Verilog identifiers or arbitrary parser constructs,
and is not wired into the normal Inspector run. The next integration step
must keep static characterization separate from simulator routing, then use
the same CSV comparison against saved normal-run labels.
