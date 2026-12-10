# First static License checkpoint

`src/license_discovery.py` replaces the prototype's external `find` and
handwritten text recognition in the neutral static path. It traverses license
documents in stable order without following repository symlinks, parses an
explicit top-source SPDX expression with `license-expression==30.4.4`, and
recognizes license texts with the offline bundled corpus in
`licenseclassifier==2026.10.0`. A top-source declaration takes precedence over
a component or repository document. Conflicting same-tier evidence stays
ambiguous. Additional recognized repository licenses are reported separately
and do not become processor-license claims.

The bounded static runner is `scripts/inspect_static.py`; it emits one report
with both HDL and License results for `scripts/compare_reference_csv.py`. On
the pinned published ibex config and checkout revision documented in
`docs/neutral_input_checkpoint.md`, its top-source SPDX declaration resolved
to `Apache-2.0`. The reference CSV comparison for that one static-only report
was **two matches (HDL and license), zero discrepancies, three unavailable
reviewed fields and seven unreviewed new fields**. The other license inventory
contained three distinct expressions. This is not legal attribution or a
simulation result.

The first source scope is intentionally narrow: a unique direct RTL top, its
header, ancestor license documents, repository root documents, and a bounded
other-license inventory. It does not yet cover README declarations, generated
source provenance, source headers beyond the selected top, modified license
text analysis, all hardware-specific license fixture families, or integration
with the normal Inspector `license_types` compatibility label. Those are
remaining License subplan gates; this checkpoint does not claim closure.
