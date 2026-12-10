# LICENSE-3B bounded class review lanes

Date: 2026-12-10. This is a work partition for the existing frozen LICENSE-3B
criterion, not a new gate. The merged `docs/license3b_dispositions.csv` at
`4092b79` has 110 differing `supported` rows. The one-time 202-config
collection in `docs/license3b_collection.json` remains fixed; all reviews are
read-only and use the pinned independent audit CSV (SHA-256
`c502f09cf14834213fdb0f85f8c5fd28dc4d8abcca442f0b8a0b82d63ea096a6`)
plus the source-identity verifier `8d83db6`.

| Lane | Existing disposition classes | Rows | Sole review output |
| --- | --- | ---: | --- |
| Complete-text evidence | `document_raw_expected_unverified` | 52 | `docs/license3b_text_class_review.md` |
| README and component scope | `readme_notice_unresolved`, `no_applicable_processor_evidence`, `component_document_terms_unresolved` | 34 | `docs/license3b_scope_class_review.md` |
| Reference and nomination | `reference_election_unresolved`, `reference_modified_terms_unresolved`, `document_raw_other_or_ambiguous`, `document_no_raw_nomination`, `same_tier_mixed_scoped_documents`, `explicit_expression_disagrees_with_reference` | 24 | `docs/license3b_reference_class_review.md` |

Each lane must list every assigned config, exact cited audit path and file
SHA-256 (or state no applicable cited processor file), relevant checkout HEAD,
reference ID, current Inspector result, and whether the evidence safely
supports an exact complete-text correction, remains modified/ambiguous, or
needs independent reference adjudication. Read-only classification cannot
promote a main ID. Workers may identify candidates for a later reviewed
production correction, but may edit only their sole output file; no tests,
matcher, corpus, ledger, checklist or disposition changes belong to them.
Known GPL body-election and Sodor modified-terms findings should be cited,
not reopened without new evidence. No HDL work or broad collection rerun is
part of these lanes.

The supervisor integrates these three disjoint summaries serially, checks
their rows form the fixed 110-row partition, then selects only justified
exact corrections with substantive-negative tests and affected-key reruns.
The 21-ID frozen M1/M2 denominator stays unchanged.
