# LICENSE-3A serialization checkpoint

## Scope

This is a bounded evidence slice of the frozen LICENSE-3A gate ("Serialize
compact/legacy results and retain license evidence through config fallback and
simulation failure, with bounded consumer tests"). It is **not** full LICENSE-3A
acceptance: the gate still depends on the open `LICENSE-2C` tier/conflict gate
(the inherited modified-MIT false positives leave the §7 classification matrix
incomplete), and no claim of full gate acceptance is recorded here. The owned
artifacts are `tests/test_license3a_serialization.py` and this document; the
only production change is the single demonstrated ordering fix in `src/main.py`
described below. `src/license_discovery.py`, the text matcher tests,
`src/neutral_workflow.py`, the root ledger/checklist, and all F03x files were
not edited. All fixtures are synthetic `core-config/v1` 1.1.0 documents; no
pinned CSV rerun, no 202-row reference comparison, and no real simulator build
are used. The MIT license text is the pinned offline corpus text from
`tests/test_license_text_adapter.py` (recognized by the installed
`licenseclassifier`); it is inlined into the new test file rather than
importing that module, because a site-packages `tests` package shadows the
repository `tests/` directory for cross-file imports.

## Neutral compact serialization

`scripts/inspect_static.py` saves sorted compact JSON with a trailing newline
(writer opens in mode `x`). With an Apache-2.0 SPDX header on the top source
and an MIT SPDX header on a configured non-top dependency, the saved report
carries `main_license: "Apache-2.0"`, `license_status: "detected"`,
`other_licenses: ["MIT"]`, and `license_evidence` with `source_revision`,
`scan_complete`, and evidence `paths` (top source only). Identical documents at
separate checkout paths serialize to byte-identical saved reports, confirming
path-independent determinism of the compact shape.

## Legacy writer ordering defect and fix (demonstrated before the edit)

**Old defect.** `src/main.py` `generate_labels_file` serialized
`'license_types': list(set(license_types))`. String-set iteration order depends
on `PYTHONHASHSEED`, so the deduplicated legacy list order changed across
processes for identical input. Pre-edit demonstration with input
`["MIT", "Apache-2.0", "MIT", "BSD-3-Clause", "GPL-3.0-only", "Apache-2.0"]`,
one subprocess per fixed seed:

| `PYTHONHASHSEED` | Saved `license_types` order (old code) |
| --- | --- |
| 0 | `["GPL-3.0-only", "MIT", "BSD-3-Clause", "Apache-2.0"]` |
| 1 | `["MIT", "BSD-3-Clause", "GPL-3.0-only", "Apache-2.0"]` |
| 2 | `["BSD-3-Clause", "MIT", "Apache-2.0", "GPL-3.0-only"]` |
| 42 | `["GPL-3.0-only", "BSD-3-Clause", "MIT", "Apache-2.0"]` |

The pre-edit test run failed exactly the two legacy ordering tests
(`assert saved_bytes[0] == saved_bytes[1] ...` — "At index 58 diff: `b'G' !=
b'M'`"), while the five neutral/failure-path tests already passed.

**Fix (smallest change).** One line at `src/main.py:629`:
`list(set(license_types))` → `list(dict.fromkeys(license_types))`, giving
deterministic first-seen dedup. No other label field, no `main_license`
selection, and no matcher semantics changed. Post-fix, all four seeds produce
the identical first-seen order `["MIT", "Apache-2.0", "BSD-3-Clause",
"GPL-3.0-only"]`, and the legacy report keeps its shape (`license_types`,
`bits`, `cache`, `cache_dimensions`, `language`, `multicycle`, `pipeline`,
`superscalar`, `isa`, `bus_type`) with no compact neutral license keys. The
ordering-only nature is safe for the known consumers:
`scripts/validate_golden_cases.py` canonicalizes lists by sorting
(`canonicalize_public_value`), and `scripts/compare_reference_csv.py` reads
only `main_license` for the license field.

## Static license evidence retained through two distinct failure paths

Both runs use the established fake-frontend pattern from
`tests/test_neutral_workflow.py` (shell `verilator` stub answering
`--version`/`-getenv`, exiting 7 at `-cc`; `src/main.py --input-format neutral`
as a subprocess; return code 1; `simulation.state: failed`,
`analysis.state: partial`). The saved JSON distinguishes the two paths:

| Path | Trigger | Failure point | License result in saved JSON | Distinguishing evidence |
| --- | --- | --- | --- | --- |
| Configured-source resolution failure | stage `simulation.exclude: ["nonexistent.v"]` | `resolve_job` → `core.sources("simulation")` raises `ContractError` (`unknown_exclusion`) **before any frontend compilation**; `characterize_static` catches it and falls back to the repository license scan | `main_license: "MIT"` (root `LICENSE` document), `license_status: "inferred"`, `other_licenses: ["Apache-2.0"]` (source header inventory) | `simulation.frontend_invocations == []`; reason contains `unknown_exclusion` |
| Fake frontend compile failure | valid configuration | stub exits 7 at the `-cc` compile step | `main_license: "Apache-2.0"` (top-source SPDX), `license_status: "detected"`, `other_licenses: ["MIT"]` (configured dependency header) | `simulation.frontend_invocations` contains the `-cc` argv |

Both retained reports carry `license_evidence.source_revision == "abc123"`,
proving the static license scan survives the failure and is serialized with
the failure record. No real compiler runs in either path.

## Legacy consumer projection

`scripts/compare_reference_csv.py` `FIELD_SPECS["license"]` uses paths
`["main_license"]` only, and `observed()` returns the first non-missing path.
Asserted directly against `evaluate()`:

- A legacy report with only `license_types` (written by `generate_labels_file`)
  projects to `unavailable` — the evaluator deliberately does **not** promote
  legacy `license_types` to a main-license claim (matching
  `docs/reference_csv_evaluation.md`).
- A neutral compact report with `main_license` projects to `match`, with the
  license alias normalizing expected `"Apache 2.0"` to the saved
  `"Apache-2.0"` (`report_path: "main_license"`).

## Commands and results

```sh
# Pre-edit demonstration (old code): the two legacy ordering tests fail.
PYTHONDONTWRITEBYTECODE=1 python -m pytest -q tests/test_license3a_serialization.py
# 2 failed, 5 passed in 1.01s  (failures: seed-order repeatability + first-seen order)

# Post-edit focused run.
PYTHONDONTWRITEBYTECODE=1 python -m pytest -q tests/test_license3a_serialization.py
# 7 passed in 1.02s

# Directly implicated existing tests (legacy writer consumers + neutral workflow + license discovery).
PYTHONDONTWRITEBYTECODE=1 python -m pytest -q \
  tests/test_hdl4a_serialization.py tests/test_neutral_workflow.py tests/test_license_discovery.py
# 41 passed in 4.18s
```

Seed probe (old code, pre-edit) and post-fix probe each ran one subprocess per
`PYTHONHASHSEED` (0/1/2/42) through `generate_labels_file`; results are the
tables above. The permanent in-test version is
`test_legacy_writer_license_types_repeat_across_hash_seeds`, which compares
saved report bytes across seeds.

## Limits

- Validation used the system Python 3.13.2 interpreter (pytest plus the
  `licenseclassifier`/`license_expression` dependencies). The pinned
  `/tmp/inspector-hdl3a-cocotb-210` venv lacks `licenseclassifier`; this is a
  pre-existing environment limit, not a regression introduced here.
- The fix covers only the demonstrated legacy `license_types` ordering defect;
  `main_license` selection, matcher semantics, and the neutral workflow were
  not modified.
- Remaining dependency for full LICENSE-3A closure: `LICENSE-2C` stays
  **Open** (modified-MIT unresolved false positives leave the original
  classification matrix incomplete). Per the freeze ledger, the full LICENSE-3A
  gate is **not** accepted here; this checkpoint records only the bounded
  serialization/fallback/failure-consumer slice.