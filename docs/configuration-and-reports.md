# Configuration and reports

The target input is a selected neutral `core-config/v1` document, source
revision and prepared wrapper. Inspector resolves ordered simulation sources,
frontend, defines, flags, libraries and generics, then records the effective
job and frontend arguments. Older flat input is an explicit compatibility
route; it is not silently interpreted as neutral input.

Inspector writes JSON results to the selected output directory. Static
`main_license` and `main_hdl` findings can remain available when later
dynamic work fails. Missing, unobservable and unsupported observations stay
distinct from a measured zero or successful classification. A normalized
observation retains source, path, index, width, physical time, phase,
visibility, bits, known mask and rejection reasons.

The [202-row comparison](reference_csv_evaluation.md) uses independently
reviewed expected fields. Blank means unreviewed; a matching CSV label is
regression evidence rather than proof of processor or wrapper behavior.
`golden_cases/` supplies separate known-core output checks.
