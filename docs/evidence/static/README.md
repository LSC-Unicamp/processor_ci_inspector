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
original baseline. The [follow-up 202-row result](static_audit_language_review_result.json)
pins Inspector `c3fb28c96b2d5d6b5beebc80d37cb735996fafe9`, the same
RV-Bench checkout and all 202 config/source identities. Its SHA-256 is
`af8c1a8d8cd15dfb6ce2b92e4925bff248995dda581041d279900f5ecc3efa60`.
The follow-up found **191/202 HDL audit matches**, eight source-set dialect
disagreements, and three unresolved configuration/preparation gaps; 14 of the
matches have independent source review. License reference agreement stayed
**184/202** with 17 unresolved mains and one provisional row. No comparison
row had an evaluation error. Ten row results changed: nine newly matched HDL
labels and `championnan_RISCV`, which became a source-scope disagreement.
The new top evidence also changed some License methods and paths, but no
License reference outcome changed.

The subsequent [dialect-aware 202-row result](static_audit_dialect_result.json)
pins Inspector `59c18e356163add53db3373fa0ae8c6655e338b0` and the same
RV-Bench revision. The file is 435,001 bytes with SHA-256
`a8d04494f8abb6a777908f9cdb7aa9a2c999c5ff694ec4a30ab7df5ca0f643c3`.
Direct RTL rows compare their static source-set dialect, while generated
framework rows retain authored `main_hdl` comparison. All eight former HDL
disagreements now match their unchanged survey values: **199/202** matches,
three unresolved top/preparation gaps, zero evaluation errors, and 22
independently source-reviewed matches. No other HDL comparison outcome
changed. License agreement remains **184/202**. The
[dialect resolution](../hdl/hdl_202_dialect_resolution.md) defines the fields,
source evidence and preprocessor limit.

The [canonical-language delta](static_audit_canonical_delta.json) records the
subsequent decision to set direct RTL `main_hdl` to the whole source-set
dialect. It pins Inspector `2dad08c631c255ff7e972c174573a29697daf853`
and has SHA-256
`66c21376a4148a8ece7f173e4c6710775d2eb04e7a3028dcb1da9e1a0bbdfe13`.
The committed-source 202-key run changed exactly eight `main_hdl` values from
Verilog to SystemVerilog, while keeping their `top_file_language=Verilog`.
The other 194 main HDL values, all 202 HDL comparison outcomes, and all 202
License mains and comparison outcomes stayed the same: **199/202 HDL** and
**184/202 License** reference matches, with zero evaluation errors. The
compact delta links to the prior full report hash and avoids copying another
full 202-row report.

The final [authored top resolution](../hdl/hdl_202_top_source_resolution.md)
uses corrected RV-Bench config inputs for Iguana, cva6 and simodense. The
[compact delta](static_audit_top_source_delta.json) pins the full 202-row run
and records exactly three HDL changes from unresolved to match. The result is
**202/202 HDL audit matches**, with 25 independently confirmed source rows,
and **184/202 License reference matches**. All License mains and comparison
outcomes stayed the same. The static run did not prepare dependencies,
compile HDL or simulate the designs.
