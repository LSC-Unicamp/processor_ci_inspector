# Inspector neutral input checkpoint

The initial resolved input boundary is `src/neutral_input.py`. It reads one
neutral core-config/v1 document, requires the caller's prepared source root,
source revision, selected frontend/version and execution defaults, then calls
the shared `load_core` and `resolve_job` contracts for the simulation stage.
The result keeps ordered simulation RTL, authored source files, include paths,
per-file VHDL libraries, top, typed selections, defines and flags separate.
Absent authored sources remain absent; explicitly empty authored sources stay
empty. Final simulator argv must be captured at the later build boundary.

This route rejects flat 2.0 and unknown majors through `load_core`, and fails
when the requested prepared source is missing. The existing main.py and
Makefile generator still consume flat input; they are not yet wired to this
projection. No neutral config is silently converted to flat form.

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

The next static characterization module must produce a saved report with its
new label and run the CSV comparison for the same configuration. A match is
review evidence; it does not establish simulation or behavioral correctness.
