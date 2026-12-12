# Inspector neutral input checkpoint

The normal Inspector CLI selects this boundary with `--input-format neutral`.
It loads one `core-config/v1` document through `load_core`, verifies the
prepared source revision, probes the selected frontend version, and calls
`resolve_job` for the simulation stage. The Makefile receives that effective
job. The flat compatibility path remains available as `--input-format legacy`,
which is the CLI default for existing callers.

RV-Bench's `adapters/inspector-rvbench/run.py` still stages flat documents and
launches this CLI without a format flag, including when
`RVB_INSPECTOR_DIR` points to a different Inspector checkout.
`scripts/validate_golden_cases.py`, `scripts/run_cores_from_file.py` and
`scripts/rerun_forwarding_revision8.py` also omit the flag. Move those
callers to an explicit flat selection and coordinate the RV-Bench Inspector
pin before changing the CLI default to neutral.

The neutral report preserves static HDL and License evidence through source
resolution, preflight, compilation, simulation failures and watchdog
termination. It records the input and effective job digests, frontend
version, failure phase, and observed frontend command arguments. Original HDL
is derived from source evidence. The selected simulator and simulation
source languages control the build.

Verilator supports compatible Verilog and SystemVerilog source lists,
simulation defines and the supported stage flags. GHDL supports native VHDL
using the work library and supported flags. Builds require an existing
`processorci_top` wrapper that instantiates the resolved top. Wrapper
parameter/generic changes, generator inputs, custom integration metadata,
mixed-language simulation and multi-library VHDL still require additional
adapters. The neutral workflow reports these cases as unsupported.

## M0 pinned baseline

- Inspector base: `RV-Bench_snapshot` f432195, with the foundation branch
  starting at 3a14a17. Other audited branch tips: `main` e121d2a and
  `regfile_interface_test` aa79b14.
- Shared neutral contract: v1.1 at bc0a055. The pinned published ibex v1.0
  config resolves against RV-Bench/cores/ibex revision
  19592a1fc7ba7e85427906cd4d86b8356b91a45d to top `ibex_top`, eight
  ordered simulation RTL sources, zero authored source entries and five
  include directories. This is input projection evidence, not simulation.
- Host tools: Cocotb 2.1.0, Verilator 5.054, GHDL 6.0.0; NVC unavailable.
- Existing saved labels in `teste/cores_utils` cover 12 of the 202 CSV keys.
  The read-only baseline comparator reports 36 matches, zero disagreements,
  24 unavailable reviewed fields and 84 unreviewed new fields on those 12.
  The other 190 configurations have no report in that directory. This is a
  historical output snapshot, not a new Inspector collection run.

## M1 normal-workflow verification

The normal neutral command completed the Cocotb processor test for ibex at
`19592a1fc7ba7e85427906cd4d86b8356b91a45d` using Cocotb 2.1.0 and Verilator
5.054. It used the published neutral v1.0 config and the workspace
`wrappers/ibex.sv` with SHA-256
`ea5b567ae37fd6c74164b33161fdfcfe47992c5de89c4e2d610151b23ae7e88b`.
`RVB_INSPECTOR_SKIP_EXPERIMENTAL=1` disabled the experimental probes.

The comparator recorded three matches for ibex (Apache-2.0, SystemVerilog
and XLEN 32), two unavailable reviewed fields (datapath organization and
superscalar) and seven unreviewed fields. The collection pass had one
report across 202 rows. Controlled tests also exercised a missing
prepared include directory, compilation failure and watchdog termination.
Native GHDL coverage is a controlled Cocotb smoke test.
