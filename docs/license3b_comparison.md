# LICENSE-3B pinned license-only comparison checkpoint

Date: 2026-12-10. **Status: Accepted under the original §6 gate.** This is the original §6 LICENSE-3B
representative-then-accessible collection comparison. It is a static,
read-only evaluation; no HDL build, simulator, source preparation or repository
code execution was used. It does not establish legal attribution.

## Inputs and repeatability

`scripts/compare_license_only.py` projects each published flat JSON's
`sim_files` (else `files`), `source_files`, `top_module` and `pre_script`
presence into the existing `discover_source_hdl` / `discover_licenses`
functions. Legacy comparison uses the unchanged `find *LICENSE*` rule and
`identify_license_type`, recording its **set of types**, not treating it as a
main-license expression. This projection does not validate a neutral
`core-config/v1` job or run a generator; that limit is recorded per row.

The source base was `/home/gabcro/Code/Processor_CI/RV-Bench`. All 202
published configs mapped to 176 accessible Git checkouts; every row records
the full checkout HEAD and config SHA-256, and no tracked checkout changes
were found. The independent `license_audit.csv` SHA-256 was
`c502f09cf14834213fdb0f85f8c5fd28dc4d8abcca442f0b8a0b82d63ea096a6`.
That audit was prepared in a separate release survey. The independent
read-only verifier at `8d83db6` compared survey and current trees: all
202 config bytes, all 176 checkout HEADs, and all 191 cited files in the
173 `supported` audit rows match exactly. See
`docs/license3b_source_identity.md`. This excludes source drift for cited
evidence, but does not prove the audit's legal interpretation. Its 173
`supported` values therefore measure **reference agreement** here; exact
local representative reviews support the smaller accuracy denominator.

Eight representative configurations were checked first: Ibex, PicoRV32,
SERV, CV32E40X, NEORV32, Rocket Chip, VexRiscv and Croc. Two same-input runs
of these eight had byte-identical semantic rows after excluding measured
seconds. The pinned PicoRV32 `COPYING` (HEAD `87c89acc1899`, SHA-256
`041ebc727233e5bf096dd41260cbb81014d3d29ca007a15f3b1807d4e9ff288e`)
was a complete ISC variant initially missed; exact reference `823c23e`
recognizes it and rejects a substantive mutation (105 focused tests passed).
Seven locally reviewed resolvable representatives then selected their
expected main ID, **7/7**. Legacy types contained the exact expected ID in
only **3/7**; legacy types do not encode a main selection. Rocket Chip is
excluded from that accuracy denominator: separate root Berkeley, SiFive and
JTAG texts do not prove the CSV's `BSD-3-Clause AND Apache-2.0` relationship,
so the new main remains unresolved pending reference adjudication.

The full pass ran **once** on `823c23e`:

```sh
PYTHONDONTWRITEBYTECODE=1 python scripts/compare_license_only.py \
  --base /home/gabcro/Code/Processor_CI/RV-Bench \
  --audit /home/gabcro/Code/Processor_CI/license_audit.csv \
  --output docs/license3b_collection.json
```

The 202-row artifact has SHA-256
`11095c981d72f2a5ed0e427560169e67ce0eec52fad85b972e1da28be7c964e3`.
Its two `TypeError` rows were **comparison projection** mistakes for VHDL
library dictionaries, not Inspector licensing errors. `e0a7337` corrected
that projection, and only NOEL-V and ReonV were rerun in
`docs/license3b_projection_correction.json` (SHA-256
`772c7fc76f1797c55ec19cf9bf14e3bb13b29a5d1495055c538572e580e74fa8`).
Both yield `unrecognized`; no full collection rerun occurred. A separate
Rift2Core finding revealed that a recognized Apache root document was
selected over a same-tier unrecognized Anti-996 document. `8d75080` now
keeps that combination ambiguous; 48 focused classification/discovery tests
pass, and only Rift2Core was rerun in
`docs/license3b_rift2core_correction.json`. Its main is null, with Apache in
`other_licenses` and `incomplete_scoped_documents` evidence. The row-by-row
merged disposition is `docs/license3b_dispositions.csv`.

## Measured outcome after the three targeted row corrections

| Measure | Result |
| --- | ---: |
| Configurations / distinct clean tracked checkout HEADs | 202 / 176 |
| Neutral main selected / any recognized main or other | 46 / 70 |
| Neutral detected / inferred / ambiguous / unrecognized / undetected | 16 / 30 / 1 / 127 / 28 |
| Legacy at least one non-`Custom License`/non-`Undetected` type | 156 |
| Previously audited `supported` rows with matching main | 45 / 173 |
| Previously audited `no_license_identified` rows with no main | 28 / 28 |
| Provisional reference rows, excluded from accuracy | 1 |
| Old / new evaluation errors after targeted projection correction | 0 / 0 |
| Neutral `scan_complete=true` / incomplete | 96 / 106 |

The legacy 156 and neutral 46 are **different measures**: legacy reports
any license-looking file anywhere and has no main/other scope, while neutral
requires applicable evidence for a main selection. The full raw run took
23.08 s wall time; cumulative old detector time was 1.23 s and new static
evaluation time 17.72 s before correcting the two projection rows. Median
per-config old/new time was 0.003/0.047 s, p95 0.015/0.245 s. The bounded
representative repeat is the stability check; the full collection was not
repeated.

The 128 supported-reference differences are individually categorized in
`docs/license3b_dispositions.csv`: 84 complete documents were nominated with
the expected raw ID but failed the deliberately strict whole-document
reference check; 29 fell to an unresolved README notice; five had other or
ambiguous raw nominations; four had no raw nomination; four had no applicable
processor evidence; Rift2Core is now ambiguous because a same-tier document
is unresolved; and airisc_core_complex has an explicit top-source
`Apache-2.0 WITH SHL-2.1` expression while the CSV has bare `SHL-2.1`
(an exception ID, not a standalone license expression). The 28 `N/A` rows
split into 23 undetected and five unrecognized evidence rows. None of these
counts is a legal accuracy percentage. Source drift of cited evidence is
excluded by `8d83db6`; the 84 strict-text misses and other differences still
require reviewed interpretation before claiming no unexplained
confirmed-baseline regression.

## Gate disposition

The one-time collection, runtime, error accounting and bounded repeatability
pieces are complete. The initial 45/173 agreement result left 128 differing
reviewed rows, including 84 strict-text coverage losses and 29 README-only
gaps. The comparison records their exact classes; it does not label those
cases as detector bugs or silently turn a fuzzy nomination into a standard
license. Further work uses the saved artifact for row-specific review and
targeted corrections, without another broad collection run. The fixed M1/M2
denominator stays 21.

The first dominant-class review at `14a0795` pinned three complete MIT,
BSD-3-Clause and Apache-2.0 source documents, each with a semantic-negative
control, and reran only seven affected keys. All seven now match the reviewed
ID. At that checkpoint, the merged dispositions had **52/173**
reference agreements and **121** remaining differences: 80 raw-expected
strict-text misses, 26 README-only notices, five other/ambiguous raw
nominations, four with no raw nomination, four without applicable processor
evidence, one same-tier ambiguity, and one explicit-expression/reference
disagreement. The raw full-pass JSON remains unchanged; the targeted rows
are in `docs/license3b_dominant_targeted.json`, with interpretation in
`docs/license3b_dominant_review.md`. LICENSE-3B remains **Open** on those
reviewed differences.

## Shared GPL-3.0 reference-election boundary

A bounded review of the remaining 80 raw-expected rows grouped them into
59 distinct tuples of audit reference and cited-file SHA-256. Nine rows
(`AUK-V-Aethia`, `NOEL-V`, `SprintRV`, `arRISCado`, `nucleusrv`,
`phoeniX`, `riscv-proc`, `riscv-processor`, `ritter-soc`) cite a byte-identical
35,149-byte root `LICENSE` with SHA-256
`3972dc9744f6499f0f9b2dbf76696f2ae7ad8af9b23dde66d6af86c9dfb36986`.
It is a GPL version 3 license body, not an explicit election of
`GPL-3.0-only` versus `GPL-3.0-or-later` for these processors. The independent
audit uses the deprecated bare `GPL-3.0` reference. The source-identity
verifier `8d83db6` confirms that the cited body bytes did not drift; it does
not supply the missing election. At least the AUK-V-Aethia rendering differs
from the bundled official GPL text at `(C)` versus `©`, which is a separate
whole-document recognition issue.

The nine rows were classified `reference_election_unresolved` in the merged
disposition CSV. This changes **no** main selection and no agreement count:
the comparison at that checkpoint remained **52/173** supported-reference
agreements and **121** differences. Its difference categories were 71 raw-expected
strict-text misses, nine reference-election unresolved, 26 README-only
notices, five other/ambiguous raw nominations, four with no raw nomination,
four without applicable processor evidence, one same-tier ambiguity and one
explicit-expression/reference disagreement. No GPL text alias or production
recognizer change follows from a body that cannot establish the expression.

## Flute, Piccolo, FemtoRV and Sodor repeated documents

The next three reference-and-cited-file groups cover 13 rows. The exact
source review, hashes, applicability decisions and semantic-negative controls
are in `docs/license3b_repeated_groups_review.md`. `aebe094` adds only the
complete Flute/Piccolo Apache-2.0 and FemtoRV root BSD-3-Clause references;
90 focused tests pass. The 13-key targeted artifact
`docs/license3b_repeated_targeted.json` records five new Apache-2.0 main
agreements. FemtoRV's nearer component document has changed liability
language, so the root BSD document remains `other_licenses`; Sodor's cited
root document has a distinct Regents disclaimer. Those eight main selections
remain unresolved. No full collection rerun or generic text relaxation was
made.

At that checkpoint, the merged dispositions had **57/173** supported-reference main
agreements and **116** differences: 58 raw-expected strict-text misses, nine
GPL reference-election ambiguities, 26 README-only notices, five
other/ambiguous raw nominations, four with no raw nomination, four without
applicable processor evidence, four FemtoRV component-document ambiguities,
four Sodor modified-terms ambiguities, one same-tier ambiguity and one
explicit-expression/reference disagreement. LICENSE-3B remains **Open**.

## Repeated MIT and SHL document review

The next bounded review covered six rows in three repeated evidence groups.
Complete root MIT documents for fedar e1/f1 and scarv/vanilla differ from the
reviewed SPDX MIT text only at the copyright owner line; the complete
pulpino/zero-riscy SHL-0.51 document differs from the already reviewed
CV32E40X operative text only in quotation typography. `21ef92b` pins those
three exact full documents with substantive-negative controls; **93/93**
focused tests pass. The six-key-only rerun in
`docs/license3b_mit_shl_targeted.json` selects all six audited main IDs.
`docs/license3b_mit_shl_review.md` records the exact source hashes, HEADs,
audit applicability and incomplete-scan limits. No full collection rerun or
general text relaxation was made.

At that checkpoint, merged dispositions had **63/173** supported-reference main
agreements and **110** differences: 52 raw-expected strict-text misses, nine
GPL reference-election ambiguities, 26 README-only notices, five
other/ambiguous raw nominations, four with no raw nomination, four without
applicable processor evidence, four FemtoRV component-document ambiguities,
four Sodor modified-terms ambiguities, one same-tier ambiguity and one
explicit-expression/reference disagreement. LICENSE-3B remains **Open**.

## Three-class read-only adjudication and MIT batch

`docs/license3b_class_review_plan.md` partitions the 110 differences above
into complete-text (52), README/component scope (34), and reference/nomination
(24) lanes. The read-only reports `50ae20a`, `8f71f65`, and `45d62f3` cover
all 110 assigned rows with exact cited-file hashes and checkout HEADs.
They identify possible exact corrections and retain modified terms, scope
conflicts and reference-expression uncertainty separately. The class reports
did not change detector output.

The first class correction `5868f39` adds 21 exact complete MIT documents
whose operative words match the pinned SPDX MIT text; only owner/year words
vary, with one omitted title. A substantive grant mutation for **each**
reference stays unresolved, and **114/114** focused tests pass. Only those
21 keys were rerun in `docs/license3b_mit_class_targeted.json`; all select
the locally reviewed MIT main ID. `docs/license3b_mit_class_checkpoint.md`
records the source pins, method and scan-coverage limits. There was no
full collection rerun or generic owner-line wildcard.

At that checkpoint, merged dispositions had **84/173** supported-reference main
agreements and **89** differences: 31 raw-expected strict-text misses, nine
GPL reference-election ambiguities, 26 README-only notices, five
other/ambiguous raw nominations, four with no raw nomination, four without
applicable processor evidence, four FemtoRV component-document ambiguities,
four Sodor modified-terms ambiguities, one same-tier ambiguity and one
explicit-expression/reference disagreement. LICENSE-3B remains **Open**.

## BSD and Apache complete-text class batch

The next family-level review selected 16 non-MIT complete documents from
the 52-row class audit: ten BSD-3-Clause, four BSD-2-Clause and two
Apache-2.0. `d5b0e40` pins exact bytes only where grant, redistribution and
disclaimer words were confirmed unchanged apart from owner lines, headings,
numbering markers or the Apache appendix copyright notice. Each pin has a
substantive-negative control; **130/130** focused tests pass. The
16-key-only rerun in `docs/license3b_standard_class_targeted.json` agrees
with the independent audit for every selected main ID. Five remaining
non-MIT candidates with changed warranty/liability subjects were withheld.
See `docs/license3b_standard_class_checkpoint.md` for the full selection,
pin and scan-coverage limits. No generic text normalizer or full collection
rerun was made.

At that checkpoint, merged dispositions had **100/173** supported-reference main
agreements and **73** differences: 15 raw-expected strict-text misses, nine
GPL reference-election ambiguities, 26 README-only notices, five
other/ambiguous raw nominations, four with no raw nomination, four without
applicable processor evidence, four FemtoRV component-document ambiguities,
four Sodor modified-terms ambiguities, one same-tier ambiguity and one
explicit-expression/reference disagreement. LICENSE-3B remains **Open**.

## Direct processor notice documents

`f32e034` pinned six complete root documents behind the direct project or
processor README notices reviewed in `docs/license3b_scope_class_review.md`:
the shared RISCV_Pipeline_Core/RISCV_Single_Cycle_Core Apache terms, Taiga
Apache terms, and the drim-s, friscv, riscv-atom and riscv32-cpu-chisel MIT
terms. Each differs from its pinned SPDX family text only in filled
owner/year or a nonoperative title. Focused tests passed **101/101** and include
substantive mutations plus nearer-component and explicit-top scope controls.
The eight-key targeted comparison in `docs/license3b_direct_scope_targeted.json`
resolved all seven selected main IDs and kept RudolV unresolved: its ISC
document changes a warranty/liability subject. See
`docs/license3b_direct_scope_checkpoint.md` for source/README pins and scan
limits. The original 202-config collection was not rerun.

At that checkpoint, merged dispositions had **107/173** supported-reference main
agreements and **66** differences: 15 strict-text misses, nine GPL
reference-election ambiguities, 19 README-only notices, five other/ambiguous
raw nominations, four with no raw nomination, four without applicable
processor evidence, four FemtoRV component-document ambiguities, four Sodor
modified-term ambiguities, one same-tier ambiguity and one explicit-expression
reference disagreement. LICENSE-3B was **Open** pending the final gate review.

## Risco family multi-role boundary

`docs/license3b_risco_scope_review.md` pins the README and three root-document
bytes for the six Baby-Risco-5, Risco-5 and Grande-Risco-5 rows. Their notices
assign CERN-OHL-P-2.0 to the processor project, MIT to software and CC BY-SA
4.0 to documentation. A bounded read-only probe shows the current parser
leaves the linked multi-role sentence unresolved; even hypothetical full-text
recognition of all three root documents yields same-tier ambiguity rather than
a role-aware main selection. A changed README role remains indistinguishable
to the current scope model. These six rows stay unresolved, and the
**107/173** agreement count is unchanged. No production edit, six-key rerun
or full collection rerun was made.

## Original gate acceptance

`docs/license3b_acceptance_review.md` audits the frozen §6 acceptance wording
against all 66 remaining supported-row differences. All 66 have explicit
row-level text, scope or reference dispositions in the three pinned class
reports. The only selected main that differs from the independent audit is
`airisc_core_complex`, where the top source explicitly declares
`Apache-2.0 WITH SHL-2.1` and the audit lists bare `SHL-2.1`. The other 65
supported differences are unresolved mains with explained strict coverage,
scope or reference limits; they are not silently promoted to a standard ID.
Seven manually reviewed resolvable representatives remain correct, while
Rocket Chip stays excluded. A fresh bounded repeat on the current code
produced identical semantic results for the same eight representatives.
The one-time 202-config collection remains the only full pass.

LICENSE-3B is **Accepted** for its reproducible comparison, documented
unresolved cases, explained confirmed-baseline differences and stable bounded
repeat. The 107/173 figure remains audit-reference agreement, not a legal
accuracy rate or a target for this gate.

## Post-acceptance review of the 66 differences

`docs/license3b_remaining_safe_review.md` revisits all 66 through the three
source-pinned class reviews while treating the LLM-assisted audit labels as
fallible. Exact complete-text references and substantive-negative tests
corrected ten configurations in an affected-key-only run. The current merged
disposition is **117/173** supported-reference agreements and **56** differences
(55 unresolved mains, one selected expression that conflicts with the audit).
`docs/license3b_remaining_safe_targeted.json` records the ten current results;
the original 202-row collection remains the historical one-time run. This
follow-up does not reopen or expand the accepted LICENSE-3B gate.

## Second review of the remaining 56

`docs/license3b_56_followup_review.md` records the source and reference review
of every previously remaining category. Exact complete ISC and EPL-2.0 texts
resolve RudolV and riscv-hls in the two-key targeted result, leaving **119/173**
supported-reference agreements and **54** differences (53 unresolved mains,
one audited-expression disagreement). It separately identifies audit shorthand
or applicability concerns for Sargantana, Vicuna, dv-cpu-rv and cva5 without
forcing the detector to reproduce those labels. The original 202-row run was
not repeated; these are merged affected-row dispositions.

## Third review of the remaining 54

`docs/license3b_54_followup_review.md` reviews all 54 differences against the
source-pinned text, scope and reference reports. Four exact notice cases now
select a main: Fede997's GPL-3.0-or-later project notice, dv-cpu-rv's explicit
GPL-3.0-or-later README with the matching GPLv3 body, and the complete Apache
2.0 leading boilerplate on each uniquely selected SuperScalar and starsea top.
The targeted four-key result is `docs/license3b_54_followup_targeted.json`.
Three rows newly agree with the audit. `dv-cpu-rv` remains a visible audit
disagreement because its source explicitly says “or any later version” while
the audit uses bare `GPL-3.0`. The merged disposition is **122/173** audit
agreements and **51** differences: 49 unresolved mains and two selected
expressions that disagree with the audit. Risco's altered CERN/CC texts,
Black Parrot's changed disclaimer and other unresolved scope/term cases were
not promoted. The accepted LICENSE-3B gate and one-time collection are unchanged.

## Fourth review of the remaining 51

`docs/license3b_51_followup_review.md` checks all 51 rows against pinned
source text, scope and reference evidence. Three complete, named custom
agreements now have deliberately defined local references: ORCA, RV12 and
simodense. Their exact text, scope constraints and fail-closed controls are
in `docs/license_local_reference_contract.md`; no standard SPDX ID or legal
equivalence is asserted. The three-key affected-row result is
`docs/license3b_51_followup_targeted.json`. The merged comparison now has
**125/173** audit-reference agreements and **48** differences (46 unresolved
mains, two selected-expression disagreements). GNU body-only election,
changed operative text, mixed component roles and unsupported custom notices
remain unresolved. The original 202-row collection was not repeated.

## Fifth review of the remaining 48

`docs/license3b_48_followup_review.md` revisits all 48 rows against current
source and scope evidence. OpenPiton_Ariane's uniquely resolved top has a
complete SHL-0.51 notice; super-riscv's uniquely resolved top explicitly
elects GPL-3.0-or-later; NaxRiscv's configured generator entrypoint and 109
other authored sources declare MIT without a conflicting tag. The three-key
result is `docs/license3b_48_followup_targeted.json`; five prior selected
controls are pinned in `docs/license3b_48_control_targeted.json`. The merged
comparison is **128/173** audit-reference agreements and **45** differences
(43 unresolved mains, two selected-expression/reference disagreements).
Nax's generated Verilog remains absent and its MIT selection is an authored
source inference, not a generated-output declaration. The one-time 202-row
collection was not repeated.

## Sixth review of the remaining 45

`docs/license3b_45_followup_review.md` checks all 45 rows against pinned
source and scope evidence. Four Sodor configurations and Black Parrot now
select exact local references for their changed operative terms; Sargantana
selects its explicit top-source expression after SystemVerilog header
recognition. The six-key-only result is
`docs/license3b_45_followup_targeted.json`; 369 focused License and HDL
discovery tests passed. These six selections disagree with the audit labels,
so merged reference agreement remains **128/173**, with **45** explained
differences: 37 unresolved mains and eight selected audit disagreements. The
accepted LICENSE-3B gate and original collection remain unchanged.

## Seventh review of the remaining 37 unresolved mains

`docs/license3b_37_followup_review.md` checks the four FemtoRV variants
against their nearer component document and `riscv` against its root text.
Each exact extracted text retains literal unfilled holder or organization
placeholders, so neither is called BSD-3-Clause. FemtoRV's distinct root BSD
document remains other-license evidence. The five-key-only result is
`docs/license3b_37_followup_targeted.json`; 376 focused static License and
HDL-discovery tests passed. All five selections disagree with the audit's
BSD-3-Clause labels. The raw reference count remains **128/173** agreements
and **45** differences, now 32 unresolved mains and 13 selected audit
disagreements. The original comparison gate and 202-row collection are
unchanged.

## Eighth review of the remaining 32 unresolved mains

`docs/license3b_32_followup_review.md` checks generated simulation jobs that
also list authored RTL. Unique top declarations in that authored set now
qualify Vicuna's explicit `Apache-2.0 WITH SHL-2.1` declaration and Vroom's
complete, pinned GPL-3.0-or-later notice; generated simulation status remains
true. `docs/license3b_32_followup_targeted.json` reruns only the nine affected
or control jobs, seven of which retain their previous main result. The 380-test
focused static suite passed. Vroom agrees with the audit, while Vicuna's bare
exception audit label omits Apache. Raw reference agreement is now
**129/173**, with **44** differences: 30 unresolved mains and 14 selected
audit disagreements. The original comparison gate and one-time collection
remain unchanged.

## Ninth review of the remaining 30 unresolved mains

`docs/license3b_30_followup_review.md` resolves the six Baby/Risco/Grande
processor configurations through exact, role-specific README and document
pins. Their processor project selects a local reference to its actual CERN
text; the separate MIT software and CC BY-SA documentation declarations
remain other-license evidence. The six-key-only result is
`docs/license3b_30_followup_targeted.json`; 391 focused static License and
HDL-discovery tests passed. These exact project texts differ from the audit's
standard CERN label, so raw agreement remains **129/173** with **44**
differences: 24 unresolved mains and 20 selected audit disagreements. The
original comparison gate and one-time collection remain unchanged.

## CVA5 conflict correction within the remaining 24

`docs/license3b_cva5_conflict_review.md` records the current root Apache
document against CVA5's pinned project Solderpad notice. The exact one-key
`docs/license3b_cva5_conflict_targeted.json` result is ambiguous and retains
Apache as other-license evidence; the 393-test focused static suite passed.
This prevents a stale inferred Apache main from obscuring the source conflict.
The raw **129/173** agreement and **44** difference totals are unchanged.

## Minerva exact project text within the remaining 24

`docs/license3b_minerva_review.md` records the complete Minerva license and
README applicability with an exact local text reference. The one-key result
is `docs/license3b_minerva_targeted.json`; substantive mutation, scope and
peer controls pass. The text has an additional contribution paragraph, so the
selected local ID deliberately disagrees with the audit's BSD-2-Clause label.
Raw agreement remains **129/173**, with **44** differences: 23 unresolved
mains and 21 selected source-backed disagreements. The accepted original
comparison gate and its one-time collection are unchanged.

## NOEL-V and ReonV configured top notices

`docs/license3b_grlib_top_review.md` records an exact, comment-only GRLIB
source-decoding correction and the two complete configured VHDL tops. Their
headers elect `GPL-2.0-or-later`, while the audit's `GPL-3.0` labels track
root document bodies. `docs/license3b_grlib_top_targeted.json` reruns only
those two jobs. Raw agreement stays **129/173**, with **44** differences:
21 unresolved mains and 23 source-backed audit disagreements. The accepted
original comparison gate and one-time collection remain unchanged.

## SCR1 exception text with an exact project notice

`docs/license3b_scr1_review.md` verifies that the root text matches the
official SHL-2.0 exception after BOM/blank-line normalization, while the
exact README and selected top apply it to SCR1. The selected expression is
`Apache-2.0 WITH SHL-2.0`, not the audit's invalid bare exception ID.
`docs/license3b_scr1_targeted.json` reruns only that job. Raw agreement
remains **129/173**, with **44** differences: 20 unresolved mains and 24
source-backed audit disagreements. No full collection was repeated.

## Ridecore and MRiscv exact mixed-term documents

`docs/license3b_combined_text_review.md` identifies the whole applicable
documents for the two processor tops and retains both grant/disclaimer
blocks in local text references. The audit's BSD-3-Clause and MIT names omit
terms in those files. The two-key-only result is
`docs/license3b_combined_text_targeted.json`. Raw agreement remains
**129/173**, with **44** differences: 18 unresolved mains and 26 selected
source-backed audit disagreements. No full collection was repeated.

## CVA6 original processor notice

`docs/license3b_cva6_original_review.md` pins the configured original
`core/cva6.sv` processor module, its complete SHL-0.51 notice, the generated
integration top relationship, ordered source profile and three distinct root
documents. The one-key result in `docs/license3b_cva6_targeted.json` selects
SHL-0.51 for the original processor with zero evaluation errors and an
incomplete unprepared dependency scan. The other root documents remain
separate evidence. Raw agreement is **130/173**, with **43** differences:
17 unresolved mains and 26 selected source-backed audit disagreements.
`docs/license3b_remaining_17_review.md` records the present unresolved set.
No full collection or simulator was rerun.

## Exact peer-document inventory for three unresolved jobs

`docs/license3b_peer_documents_review.md` pins the complete riscv-boom BSD
and shared SiFive Apache texts as exact standard variants, plus three
inventory-only custom texts for Rocket Berkeley/JTAG and Rift's Anti 996
draft. The three-key result in `docs/license3b_peer_documents_targeted.json`
retains ambiguous mains while preserving more source-backed
`other_licenses` evidence. Raw agreement remains **130/173** with **43**
differences (17 unresolved mains and 26 selected audit disagreements). No
compound `AND` expression, full collection or simulator run was added.
Three other source folders contain the same exact document bytes; the
affected-key controls in `docs/license3b_peer_documents_controls.json`
preserve all three prior mains.

## Six remaining non-GNU unresolved mains

`docs/license3b_non_gnu_remaining_recheck.md` and its six-key JSON rerun
review PulseRain_RISCV_MCU, Rift2Core, cva5, e603_hbird, riscv-boom and
rocket-chip at their pinned source and config revisions. All six evaluations
completed without error and retained null mains. The E603 README's pinned
academic-use restriction is now reported as `unrecognized` processor evidence
instead of `undetected`; it does not supply complete processor license terms
or establish the survey's proposed local ID. The other five remain unresolved
for the documented version-election, scope or compound-expression reasons.
Raw audit-reference agreement remains **130/173**, with **17** unresolved
mains and **26** selected source-backed audit disagreements. This was an
affected-key-only static rerun, not another 202-config collection.

## Explicit-source reference adjudication

`docs/license3b_explicit_reference_adjudication.md` independently rechecks
seven already selected mains against pinned top-source or project declarations.
The generated audit labels are contradicted by the selected source: two
GRLIB GPL-2.0-or-later notices, three Apache-2.0 WITH SHL-2.1 top tags, one
explicit GPL-3.0-or-later README and one SCR1 Apache-2.0 WITH SHL-2.0
project notice. The Inspector values already match those source expressions;
no detector edit or new main selection follows. Historical raw agreement
remains 130/173, with 17 null mains and 26 source-backed audit disagreements.

`docs/license3b_remaining_selected_19_review.md` and its affected-key JSON
rerun verify the other 19 selected-main disagreements against exact checkout
and packaged local-reference bytes. Together with the seven declarations,
all 26 selected-main disagreements have source-backed, reviewable reasons for
not copying the generated audit's standard labels. The 17 null mains still
need separate applicability or version-election evidence. No production
selection changed and no full collection was repeated.

`docs/license3b_remaining_evidence_requests.md` enumerates the missing
project elections, complete custom terms and processor-scope statements for
the 17 null mains. The current plan does not support converting a generic
GNU body into a version election or treating peer documents as an `AND`/`OR`
expression without source evidence.

## Accepted unresolved policy for the remaining 17

The user chose to keep the 17 null mains unresolved under the current
evidence policy. `docs/license3b_unresolved_policy_decision.md` records that
decision and the 17-key verification in
`docs/license3b_accepted_unresolved_17.json`: 13 `unrecognized`, four
`ambiguous`, zero evaluation errors and unchanged pinned source HEADs. The
other 26 disagreements have source-backed selections. The historical raw
130/173 comparison is preserved; the 17 nulls are intentional classifications
until authoritative project evidence changes a particular case.
