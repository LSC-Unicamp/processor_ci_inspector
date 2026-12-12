# Golden cases and reviewed static audits

The `*_labels.json` files are historical public-label examples. The two
`*_audit_reviewed.csv` files are 202-key static comparison references for
License and authored HDL. They come from separately prepared surveys:
`license_audit.csv` SHA-256 `c502f09cf14834213fdb0f85f8c5fd28dc4d8abcca442f0b8a0b82d63ea096a6`
and `hdl_audit.csv` SHA-256
`293cc4b81723a049f21aabc6ae65781f941a7c26f9eaebc70235406bd06a6d4b`.
The earlier License and HDL checkpoints pin their source identity. Survey
evidence paths were made relative to the RV-Bench root.

`license_audit_reviewed.csv` retains each survey value in
`original_csv_license`. Its `csv_license` applies only the **26** source-backed
corrections already reviewed in
[seven explicit declarations](../docs/evidence/license/license3b_explicit_reference_adjudication.md)
and [19 exact local texts](../docs/evidence/license/license3b_remaining_selected_19_review.md).
The 17 unresolved mains retain their survey candidate but have
`reference_status=unresolved_main`; no detector result is manufactured for
them. The 28 `no_license_identified` rows mean no main was identified by the
survey, not that the repository has no license. One provisional row is kept
outside reviewed accuracy claims.

`hdl_audit_reviewed.csv` retains all 202 survey values. Twenty-five independent
source confirmations are marked `confirmed`: the original five, nine
recovered by the [20-row language review](../docs/evidence/hdl/hdl_202_language_adjudication.md),
eight distinguished by the
[source-set dialect review](../docs/evidence/hdl/hdl_202_dialect_resolution.md),
and three resolved through
[authored top inputs](../docs/evidence/hdl/hdl_202_top_source_resolution.md).
No HDL row remains `uncertain`; 177 rows remain
`unreviewed`. The earlier
[HDL-4B review](../docs/evidence/hdl/hdl4b_pinned_evaluation.md) remains the
baseline. No HDL survey value was changed to fit a detector output.

Both CSVs include the accepted config SHA-256 and checkout HEAD for each
row. [compare_static_audit.py](../scripts/compare_static_audit.py) refuses a
changed config, checkout or tracked source tree before comparing that key.
Agreement with an audit is reported separately from independently reviewed
accuracy. This static projection does not run generators, HDL tools or
simulators.
