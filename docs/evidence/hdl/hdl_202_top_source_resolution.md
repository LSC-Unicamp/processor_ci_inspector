# Authored top inputs for the last three Language rows

Date: 2026-12-12. The corrected RV-Bench configuration commit is
`a5c85223b0da19e3c7f512666d0b5698c53183ad`. The configuration schema
now distinguishes `source_top_module`, used to inspect authored source, from
`top_module`, used for elaboration. The ordered compilation inputs and
simulation top were not changed. The RV-Bench note at
`docs/audits/configuration-discovery/authored-top-inputs.md` records the
checkout, file, and configuration hashes.

| Config | Elaboration top | Authored top and source | Static Language result |
| --- | --- | --- | --- |
| Iguana | `cva6` in prepared Bender dependencies | `iguana_chip` in `hw/iguana_chip.sv` | SystemVerilog |
| cva6 | patch-added `cva6_processorci` | `cva6` in `core/cva6.sv` | SystemVerilog |
| simodense | `Core` | `Core` in `FPGA_Implementation_AXI_peripheral/cpu.v`, included by `system.v` | Verilog |

For Iguana and cva6, the selected simulation files still include unavailable
prepared dependencies. The authored files exist at the pinned checkout HEADs,
and each names one matching source top. For simodense, `cpu.v` is now listed
with `system.v` as authored source while the compile list remains unchanged:
`system.v` already includes `cpu.v`. Adding it to that list would compile its
modules twice. These are source-language findings; they do not prove that a
prepared design compiles or runs.

The static comparison passes the authored top to Language discovery. License
discovery keeps the elaboration top when the names differ, preserving its
existing scoped attribution. The [compact 202-row delta](../static/static_audit_top_source_delta.json)
pins the full report hash and shows exactly three HDL outcomes changing from
unresolved to match; all 202 License mains and comparison outcomes stayed the
same. The full static run found **202/202 HDL reference matches**, including
25 independently reviewed source rows, and **184/202 License reference
matches**, with 17 unresolved License mains and one provisional License row.
There were no evaluation errors. The other 177 HDL matches remain survey
comparisons rather than independent source confirmations.
