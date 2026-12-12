# 202-config static License and HDL comparison

Date: 2026-12-12. Inspector commit `2ccfcc5ccc0bfa35f064bd93198d1e8fd00cdd89`.
The [saved result](static_audit_202_result.json) has 202 rows, 340,136 bytes
and SHA-256 `f628f0e49f5ae78cd478cc95545506a35c534062763fa25b40d41b55bd44334a`.
The RV-Bench checkout was `bc479527debe00bee704f16a86b2ae739114adad`.
All 202 config hashes and 176 distinct checkout HEADs matched the reviewed
CSV pins; zero tracked checkouts were dirty and no row had an evaluation error.

```bash
PYTHONDONTWRITEBYTECODE=1 python scripts/compare_static_audit.py \
  --base /home/gabcro/Code/Processor_CI/RV-Bench \
  --output docs/evidence/static/static_audit_202_result.json
```

The full static pass took 22.74 seconds. It did not run `pre_script`, a model,
an HDL compiler or a simulator. Forty-four configurations lack at least one
selected file: 39 have generated RTL awaiting preparation, and five are
direct-source gaps. No authored `source_files` entry was missing. The command
compares authored HDL (`main_hdl`) and the scoped selected License main
(`main_license`); it does not evaluate GPR or Datapath labels.

| Area | Reference matches | Other outcomes | Reference interpretation |
| --- | ---: | --- | --- |
| License | **184/202** | 17 unresolved mains; one provisional row | 130 matching survey-supported rows, all 26 source-reviewed corrections, and 28 null `no_license_identified` rows |
| HDL | **182/202** | Seven disagreements; 13 unresolved detections | Five independently confirmed matches; 177 survey-only matches |

Both exceed a simple majority of the 202 configs. This is **reference
agreement**, not a 202-row accuracy or legal-attribution claim. The original
unamended License survey would match 158 rows (130 supported values plus 28
nulls). The 26 changed License cells are the exact reviewed expressions and
local-text IDs in the [golden audit notes](../../../golden_cases/README.md).
The 17 unresolved mains remain null. The HDL audit retains the seven disputed
values and marks them, with the 13 unresolved rows, uncertain; the detector
was not changed to fit the survey.

The same command was run once more for `ibex`, `picorv32`, `VexRiscv`,
`NOEL-V` and `soft_riscv`. All five complete semantic row objects matched the
full collection exactly. The repeat preserved the NOEL-V License correction
and the soft_riscv HDL disagreement.

The later [20-row HDL investigation](../hdl/hdl_202_language_adjudication.md)
resolved nine previously unavailable language rows by handling configured
headers and comment-only encoding damage. This saved result remains the
original baseline; the follow-up comparison has a separate checkpoint.
