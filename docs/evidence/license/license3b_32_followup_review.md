# Authored RTL tops in generated simulation jobs

Date: 2026-12-11. This follows `docs/license3b_37_followup_review.md`.
Some legacy configurations run a preparation script yet list their original
authored RTL separately from the generated simulation closure. HDL discovery
previously skipped every top declaration when `generated=true`, including
unique declarations in that authored RTL set. `7f4698b` checks only the
configured authored RTL for the declared top, keeps `generated_rtl=true` for
the job, and leaves missing or duplicate authored tops unresolved.

| Configuration | Pinned top evidence | Selected main |
| --- | --- | --- |
| `Vicuna` | The uniquely resolved authored `rtl/vproc_top.sv`, SHA-256 `f4e1a2a4c73304a4906fe08298a4a43e99db11a3c05146026f3f15535b0df93c`, starts with `SPDX-License-Identifier: Apache-2.0 WITH SHL-2.1`. The root SHL wraparound and README distinguish Ibex and CV32E40X submodules; this selected expression is for the configured top, not a claim that every dependency shares it. | `Apache-2.0 WITH SHL-2.1` (`detected`) |
| `Vroom` | The uniquely resolved authored `rv/chip.sv`, SHA-256 `977ef952796e0e4205ef8ca6e48a13384eaacf6010e224ccfce35f2db68d497f`, has a complete leading GPL version 3 **or later** notice. The exact 778-byte prefix is pinned as `tests/fixtures/license_source_notices/vroom.txt`, SHA-256 `f518364176741b3a39744a9f8c3ee798dc14ef199ef521e50f1ac0e739978db4`; changing the election or adding a restriction fails closed. The README's possible dual licensing and imported component terms are not flattened into this main expression. | `GPL-3.0-or-later` (`detected`) |

`docs/license3b_32_followup_targeted.json` records these two cases and all
seven other pinned generated-job configurations with authored RTL tops or
original-source controls. The other seven retained their previous main
selections or lack of one: Cores-VeeR-EH1/EH2/EL2, Croc, Iguana, cva6 and
pulpino. The three VeeR rows and Croc now cite their top declaration as
detected evidence; cva6 remains ambiguous between scoped documents. The
result pins source/config revisions, Inspector commit
`7f4698b`, new evidence/status and zero evaluation errors. The combined
focused License and HDL-discovery suite passed **380/380**. No simulator or
202-config collection was rerun.

Vroom now agrees with its audit reference. Vicuna's audit uses bare
`SHL-2.1`, while the selected source explicitly says
`Apache-2.0 WITH SHL-2.1`; that disagreement remains. Raw audit-reference
agreement rises to **129/173** with **44** differences: 30 unresolved mains
and 14 selected source-backed audit disagreements. The unresolved cases
remain documented by category in `docs/license3b_dispositions.csv`.
