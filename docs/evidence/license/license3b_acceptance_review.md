# LICENSE-3B original-gate acceptance review

Historical acceptance snapshot. Its 107/173 and 66-difference counts are
from the original gate review; current dispositions are in
`docs/license3b_comparison.md` and `docs/license3b_remaining_17_review.md`.

Date: 2026-12-10. This review applies the unchanged acceptance gate in
`inspector_license_discovery_refactoring_plan.md` §6 LICENSE 3B: reproducible
comparison; no unexplained regressions on confirmed baseline cases; documented
unresolved cases; stable output on a bounded repeat. It is a comparison gate,
not a requirement to make every independent audit row agree with Inspector.
No 202-config collection or source preparation was repeated for this review.

## Pinned comparison and measured coverage

The one-time 202-config artifact `docs/license3b_collection.json` has SHA-256
`11095c981d72f2a5ed0e427560169e67ce0eec52fad85b972e1da28be7c964e3`.
Its projection-only VHDL dictionary errors were corrected at `e0a7337`
with a two-key rerun, leaving **zero old and zero new evaluation errors**.
The comparison records 202 accessible configurations over 176 source checkout
HEADs, old detector coverage (156 configs with any non-custom/non-undetected
type), static status counts, scan completeness (96 complete, 106 incomplete),
and original wall/median/p95 runtimes (23.08 s; old/new median 0.003/0.047 s;
p95 0.015/0.245 s). Those timings are from the one-time pass, not a new
benchmark. The independent audit SHA-256 is
`c502f09cf14834213fdb0f85f8c5fd28dc4d8abcca442f0b8a0b82d63ea096a6`.
Source-identity verifier `8d83db6` found matching bytes for all 202 config
files, 176 checkout HEADs and 191 cited files in 173 supported rows. This
establishes comparable inputs, not correctness of the audit's legal labels.

The original eight manually reviewed representatives still yield seven
resolvable main expressions matching their locally reviewed references;
Rocket Chip remains excluded because its separate Berkeley, SiFive and JTAG
terms do not establish the audit's compound `AND` expression. The finite
standard/hardware/modified-text corpus passed 229 focused tests at LICENSE-0
acceptance, with unreviewed renderings fail-closed. These are the defensible
accuracy denominators. The merged disposition table has **107/173**
supported-reference main agreements, 65 unresolved supported mains and one
different selected expression. Agreement with 173 audit labels is reported as
a comparison count, not collection-wide legal or identification accuracy.
All 28 `no_license_identified` audit rows still have no Inspector main.

The current accepted code was repeated on the same eight representative keys
(`ibex`, `picorv32`, `serv`, `cv32e40x`, `neorv32`, `rocket-chip`, `VexRiscv`,
`Croc`) with the same script and pinned inputs. Both runs had zero setup,
legacy or new evaluation errors. After removing only `wall_seconds`,
`old_seconds` and `new_seconds`, the eight-row JSON outputs were byte-identical,
SHA-256 `8e4afb4e30d5b866500e1ece3b934fcc56fa641b84db2317993b86354ad8dd28`,
at Inspector HEAD `b66c0aec235f2247bd03fbc93624292b5499d90d`. Seven
resolvable main IDs matched; Rocket Chip remained unresolved. This is the
required bounded stability check, not a second full collection pass.

```sh
for suffix in a b; do
  PYTHONDONTWRITEBYTECODE=1 python3 scripts/compare_license_only.py \
    --base /home/gabcro/Code/Processor_CI/RV-Bench \
    --audit /home/gabcro/Code/Processor_CI/license_audit.csv \
    --output /tmp/license3b-acceptance-repeat-${suffix}.json \
    --keys ibex picorv32 serv cv32e40x neorv32 rocket-chip VexRiscv Croc
done
```

## Every remaining difference has a bounded disposition

The 66 remaining supported-row differences are a subset of the three pinned
class reports: 15/15 in `docs/license3b_text_class_review.md`, 27/27 in
`docs/license3b_scope_class_review.md`, and 24/24 in
`docs/license3b_reference_class_review.md`. The merged row-level record is
`docs/license3b_dispositions.csv`. Every one of the 66 keys was checked to
occur in its assigned class report. The categories below retain the exact
disposition denominator; none silently becomes a legal accuracy failure or a
new mandatory gate.

| Current disposition | Rows | Explanation of unresolved result |
| --- | ---: | --- |
| Complete text not approved by strict verifier | 15 | Two modified operative texts, three wrong scope/applicability, three GNU election/reference ambiguities, two families without a pinned authoritative comparison, and five named-holder/warranty variants withheld from exact pins pending a reviewed variation boundary. These are known strict-coverage limits; the raw fuzzy nomination is not safety proof. |
| README notice unresolved | 19 | Bounded parser cannot resolve all cited notices or their application. Six Risco rows have explicit but unsupported hardware/software/documentation roles, documented in `docs/license3b_risco_scope_review.md`; other rows include stale links, component exclusions, modified terms and unproved references. |
| GPL version election unresolved | 9 | The common GPLv3 body cannot elect `-only` versus `-or-later`; audit's bare deprecated `GPL-3.0` is insufficient. |
| Other or ambiguous raw nomination | 5 | GPL/commercial and component `AND` relationships or version elections are not established by the cited documents. |
| No applicable processor evidence | 4 | The cited header or document is not established as the configured processor's governing main evidence by the current scope route. |
| No raw nomination | 4 | MulanPSL/custom/SHL documents or excerpts need independent full-text or expression adjudication; lack of a fuzzy nomination does not justify inventing an ID. |
| Nearer FemtoRV component terms | 4 | Modified nearer component text blocks the otherwise recognized root BSD document from selecting a main. |
| Sodor modified terms | 4 | Shared Regents disclaimer text differs substantively from standard BSD-3-Clause. |
| Same-tier mixed documents | 1 | Rift2Core's recognized Apache text and unresolved Anti-996 text correctly produce ambiguity after `8d75080`. |
| Explicit expression disagrees with reference | 1 | `airisc_core_complex` has an applicable top-source `Apache-2.0 WITH SHL-2.1` declaration; the audit's bare `SHL-2.1` is an exception ID rather than that full expression. |

The **one selected nonmatching expression** is thus the reviewed
`airisc_core_complex` reference disagreement, not an unexplained Inspector
regression. The 65 unresolved main results include known coverage gaps on
some source-identical, plausibly confirmed references, such as full texts
outside the approved strict corpus and direct notices outside the bounded
parser. Their mechanisms and evidence are documented; this acceptance does
not recast them as correct legal classifications or promise full coverage.
No row remains an unexplained confirmed-baseline regression. The small
reviewed representative accuracy claim and the legacy-versus-neutral coverage
comparison stay separate from the 107/173 reference-agreement count.

## Decision and limits

The original LICENSE-3B acceptance gate is met: reproducible pinned report,
representative-first and single accessible collection, old/new coverage and
error/runtime accounting, row-level difference explanations, and stable
bounded repeat. The unresolved 66 rows remain visible and fail closed; they
are not additional acceptance conditions under the frozen gate. No cache was
added because the measured one-time runtime did not warrant it. No general
multi-role README parser, new matcher, collection-wide accuracy rate, legal
attribution or exhaustive additional-license inventory is claimed.
