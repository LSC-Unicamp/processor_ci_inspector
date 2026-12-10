# LICENSE-1B, LICENSE-2C and LICENSE-3A acceptance review

Date: 2026-12-10. This review applies the three existing, finite acceptance
gates in the detailed License plan §6. It leaves the 21-ID frozen M1/M2
denominator unchanged. LICENSE-0 was accepted separately at `436b063`.

## LICENSE-1B: offline adapters and conservative recognition

**Accepted against the pinned corpus.** `licenseclassifier==2026.10.0`
nominates document IDs; `src/license_discovery.py` requires the *entire*
document to match an independently pinned complete text for that ID, ignoring
only whitespace runs. The verifier does not trust a fuzzy score or span and
does not wildcard copyright lines or clauses. Unsupported documents and
semantic mutations remain unresolved with path evidence. The fixed reference
set includes reviewed MIT, Apache-2.0, BSD-2/3-Clause, ISC, Zlib, CC0/CC-BY,
Solderpad, CERN OHL and TAPR-OHL-1.0 documents and the recorded complete-text
variants. The 229-test focused corpus covers canonical and reviewed variants,
copyright-line and operative-clause restrictions, truncated text, unrelated
text, independent complete texts, invalid declarations, and the exact
hardware and exception IDs. GNU `-only`/`-or-later` elections are preserved
from explicit declarations; byte-identical GNU body pairs remain unresolved
rather than gaining a guessed election. Bare TAPR-OHL and standalone exception
text remain unsupported.

`license-expression==30.4.4` validates explicit SPDX declarations offline;
the focused fixtures preserve `OR`, `AND`, `WITH`, versions and elections.
Both dependency versions and installed data digests are pinned in
`docs/license0_acceptance.md`. This is acceptance of the reviewed, finite
corpus, not a claim that arbitrary legitimate renderings are recognized or
that every possible semantic mutation is identified. Unreviewed renderings
fail closed. No legal conclusion follows from recognition.

## LICENSE-2C: main and other classification

**Accepted against the original §7.1 matrix.** All 19 synthetic scenarios
pass through the real `discover_licenses` pipeline, with authentic neutral
configuration inputs where needed. They cover processor versus repository
scope, vendor-heavy dependencies, component conflicts, header-only evidence,
explicit dual licensing, missing/generated input, unreadable/unrecognized
documents, modified MIT, and repeatability. The classifier never creates an
`AND`, `OR` or `WITH` relationship from separate documents or source counts.
The 229-test combined corpus includes this matrix and the accepted 1B
dependency. This gate classifies recognized evidence; it does not assert
exhaustive repository coverage or legal applicability.

## LICENSE-3A: serialization and failure retention

**Accepted against the bounded integration gate.** `cec6fe3` corrected
legacy `license_types` deduplication to stable first-seen order and verified
byte-identical output across four hash seeds. Neutral compact results retain
`main_license`, `other_licenses`, status and compact evidence on both a
configured-source failure and a fake frontend compile failure. The CSV
consumer reads neutral `main_license`; it does not promote legacy
`license_types` to a main-license claim. On the accepted tree,
`PYTHONDONTWRITEBYTECODE=1 python -m pytest -q -p no:cacheprovider
tests/test_license3a_serialization.py tests/test_neutral_workflow.py`
passed **12/12**. The dependency manifest pins the two offline libraries;
these fixtures use the supported host Python 3.13.2, with no real simulator.

## Validation boundary and next gate

The supervisor and main coordinator independently ran the seven focused
LICENSE-0/1B/2C modules listed in `docs/license0_acceptance.md`: **229/229
passed, no skips**. The five direct pinned static main selections (Ibex,
VexRiscv, CV32E40X, NEORV32 and Croc) remain as previously reviewed. No
saved pinned `main_license` changed in this bounded review, so the 202-row
comparison was not repeated in this earlier M1 review. LICENSE-3B was pending
here: it required a one-time representative and accessible pinned license-only
comparison with reviewed reference denominators, errors, runtime and stable
repeatability.

The later original-gate review in `docs/license3b_acceptance_review.md`
accepts LICENSE-3B with 66 documented unresolved or reference-disputed rows
and no second full collection pass.
