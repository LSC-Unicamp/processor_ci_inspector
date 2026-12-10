# LICENSE-0 finite baseline acceptance

Date: 2026-12-10. This review applies the original finite LICENSE-0 gate in
the detailed License plan §4.1 and §6. It does not accept general text
matching, legal attribution, LICENSE-1B/2C, or the later pinned collection.

## Baseline and consumer boundary

The accepted neutral baseline `830c715` pinned the input and static report
path. The snapshot branch `RV-Bench_snapshot` at `f432195` writes legacy
`license_types` through `src/main.py` using the old `src/license.py` recognizer;
its writer deduplicates with a set. The current legacy writer retains that
list-shaped field and now uses first-seen deduplication (`cec6fe3`).
`scripts/validate_golden_cases.py` compares public list fields without order
sensitivity. The neutral route calls `discover_licenses` through
`src/neutral_workflow.py` and emits `main_license`, `other_licenses`, status
and compact evidence. The 202-row CSV adapter reads `main_license` for its
license field; it does not turn legacy `license_types` into a main-license
claim. The no-flag CLI remains legacy until callers migrate.

## Offline dependency and data pins

`requirements.txt` pins directly importable `licenseclassifier==2026.10.0`
and `license-expression==30.4.4`. The combined tests ran under Python 3.13.2
without network access or a scanner service. The installed package directories
are 1.7 MiB and 1.2 MiB respectively. Their checked data SHA-256 pins are:

| Installed data | SHA-256 |
| --- | --- |
| `licenseclassifier/_engine/licenses.json.gz` | `597fa1c38a63ca68e11b71128d5257ed94cd2a28d433f369bdaab786992b3377` |
| `licenseclassifier/_engine/scanner.bin.gz` | `0ef9c0cd4b631b59dd2e374b8929a01317cee1f1dc72391bcaef3d3fdc3a08b7` |
| `license_expression/data/scancode-licensedb-index.json` | `d7594273825a68b2d5676d76d336c560210072f07a77edb193ad608694067596` |

SPDX license-list-data v3.27.0 is pinned to peeled commit
`d46e94e2c78ceede1cfc63cfa0396472d2798d4c`; the reviewed SPDX v3.0
standard-text variants and Choose a License CERN variant have separate exact
commits and SHA-256 values in
[the variation checkpoint](license_variation_corpus_checkpoint.md). Runtime
recognition uses only bundled complete texts and the installed offline
libraries. The RV-Bench Dockerfile selects Python 3.13, but this focused
Inspector corpus was executed on the host Python 3.13.2, not inside that
container.

## Finite required corpus disposition

| Original §4.1 family or rule | Accepted evidence |
| --- | --- |
| MIT, Apache-2.0, BSD-2/3-Clause, ISC, Zlib | Official complete texts plus independently pinned complete MIT, Apache, BSD-2, ISC and Zlib variations; `81409f4`, `5114699`, `4272294`. Canonical BSD-3-Clause now resolves through document discovery. |
| Common Creative Commons | Exact CC0-1.0, CC-BY-4.0 and CC-BY-SA-4.0 official texts; complete-tail and operative-clause negatives remain unresolved (`81409f4`, `6329339`). |
| Solderpad, CERN OHL, TAPR OHL | SHL-0.5/0.51, CERN-OHL-1.1/1.2/P/W/S-2.0 and plan-corrected TAPR-OHL-1.0 exact documents and headers; Apache-2.0 WITH SHL-2.0/2.1 declarations retain the exception. Exception text and bare TAPR-OHL remain unresolved (`789aa87`). |
| GPL/LGPL versions and elections | Eight explicit GPL-2.0/3.0 and LGPL-2.1/3.0 `-only`/`-or-later` declarations, operators, README and main/other scope are preserved (`5a268fb`, `54b9b80`). Each official only/or-later body pair is byte-identical, so body-only text remains unrecognized with path evidence rather than electing an SPDX expression, as required by §4.4. |
| Modified and unknown text | Whole-document verification rejects the reviewed copyright-line, appended restriction, operative-clause and truncated-tail changes. The earlier MIT false positives are fixed by `b9fe77e`; unlisted texts stay unresolved. |

The supervisor and main coordinator each ran the same focused set:
`PYTHONDONTWRITEBYTECODE=1 python -m pytest -q -p no:cacheprovider
tests/test_license_hardware_id_corpus.py tests/test_license_gnu_semantics.py
tests/test_license_variation_corpus.py tests/test_license_text_adapter.py
tests/test_license_discovery.py tests/test_license_headers.py
tests/test_license2c_matrix.py` — **229 passed, no skips**. These are static
classification and consumer tests, not simulation or a legal accuracy
estimate.

At the five pinned checkout HEADs, direct static discovery still selected
Ibex `Apache-2.0`, VexRiscv `MIT`, CV32E40X `SHL-0.51`, NEORV32
`BSD-3-Clause`, and Croc `SHL-0.51`. The first four selected results and
methods were rechecked with their neutral v1.1 inputs after the exact-text
changes; all matched their previously reviewed values. No saved pinned
`main_license` field changed, so the 202-row evaluator was not rerun for this
fixture review. Earlier four-report evidence was 8 static matches, zero
discrepancies, 12 unavailable dynamic fields and 28 unreviewed fields.

**Decision:** LICENSE-0 meets its reproducible finite baseline, consumer-map,
offline dependency and reviewed corpus gate. Broader legitimate variations,
arbitrary semantic modification safety and family-level GNU body diagnostics
remain explicit coverage limits. The subsequent finite LICENSE-1B/2C review
is recorded separately in `docs/license_m1_acceptance.md`.
