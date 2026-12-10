# LICENSE-0/1B §4.1 hardware corpus audit

Date: 2026-12-10. Base: accepted `f3f9624`. Scope: finite, read-only corpus evidence for the hardware rows of [License plan §4.1](/home/gabcro/Code/Processor_CI/processor_ci_inspector_refactoring_plans/inspector_license_discovery_refactoring_plan.md), alongside [strict verifier checkpoint](license_strict_verifier_checkpoint.md) and [matcher comparison](license_matcher_comparison.md). This does not change production matching or close LICENSE-0/1B. Classification observations are technical evidence, not legal equivalence findings.

## Independent source and exact bytes

SPDX `license-list-data` annotated tag `v3.27.0` resolves to tag object `60e0de29cbcf3e83bf9d5e299972a1969516d918` and peeled commit `d46e94e2c78ceede1cfc63cfa0396472d2798d4c`. All URLs below use the commit, not a moving branch. Its [`json/licenses.json`](https://raw.githubusercontent.com/spdx/license-list-data/d46e94e2c78ceede1cfc63cfa0396472d2798d4c/json/licenses.json) is SHA-256 `157789ba91984aecba5c67b84168dbbd41a235b910a7569aa64bf42a88b24290`; [`json/exceptions.json`](https://raw.githubusercontent.com/spdx/license-list-data/d46e94e2c78ceede1cfc63cfa0396472d2798d4c/json/exceptions.json) is `650f497016c3a979ec4062067625aedfc10211220abb3b587ca1fb05a22c34eb`. Both were inspected for ID, type and deprecation. The available IDs below are not deprecated in these indexes. The full texts were downloaded into `/tmp/license_hardware_corpus_3_27`, outside the repository, from `https://raw.githubusercontent.com/spdx/license-list-data/<commit>/text/<ID>.txt`.

| SPDX ID | Type | Bytes | SHA-256 of `text/<ID>.txt` |
| --- | --- | ---: | --- |
| `SHL-0.5` | license | 11386 | `e6e27c5b0e01fadc487f39caa237935b7365891bde56b6962188846f1eec6ad2` |
| `SHL-0.51` | license | 11399 | `3a8703a66bc3ac9a0c001549499b2528b01bc0e5a12c6fd968f7551e5b320448` |
| `CERN-OHL-1.1` | license | 8114 | `6d1ef4fa73531fc09cb7e8dbe6d0f11dee648d3d219182f33bfd8eec9dc15f8f` |
| `CERN-OHL-1.2` | license | 9168 | `e5d8c837f87ce76c91e5595e71e55e6f25595fb406617563dfe15453ec5e97c3` |
| `CERN-OHL-P-2.0` | license | 8855 | `eeecc593866fa1c3b80189c7e3dc0ceb77740557fa92f81771f891cc54c579cb` |
| `CERN-OHL-W-2.0` | license | 14529 | `c1432111d0aeefc9d1ced8105d2d4ed07d5dcb1fd43abb5d4616c4f9ef96e08f` |
| `CERN-OHL-S-2.0` | license | 13419 | `d6475a84171f0cf7ff52667dea714df268fc65cea42f0bf328b0b70d4cd0ebab` |
| `SHL-2.0` | exception | 2750 | `0d4bb5faca4b9bb1b22a56369bc7f3380a8ee5a2d228f0ebcd2fe95d8b10a62f` |
| `SHL-2.1` | exception | 4484 | `6fa7fc99563ae8b86d910c33820be9af08052b7c527bd61d5661b0c2cbd623e9` |
| `TAPR-OHL-1.0` | license | 13932 | `b388f10f05822629ebd5c9b0779d3043d1a94e7e88ce7bb6b2cf6a098dc012ba` |

**Unsupported exact plan ID:** `TAPR-OHL` is absent from both v3.27.0 indexes and has no `text/TAPR-OHL.txt`; the available, nondeprecated ID is `TAPR-OHL-1.0`. Its text is probed as a related control only. Do not silently rename a `TAPR-OHL` declaration to `TAPR-OHL-1.0`. `SHL-2.0` and `SHL-2.1` are exceptions, not license IDs; the available exception texts alone do not establish a complete license expression.

## Bounded probe matrix

Installed packages: `licenseclassifier==2026.10.0`, `license-expression==30.4.4`. “Raw” means IDs from `identify_license(text)`; “strict” means those nominated IDs passed to `src.license_discovery._verified_document_ids(text, candidates)`. `-` means no ID. The positive is the entire SPDX text above. For the clause mutation, the **first** occurrence was replaced as specified below. The notice negative appends `No commercial use is permitted.` to the whole document. The copyright negative prepends `Copyright (c) 2026 Example. No commercial use.`. All negative examples are deliberately nonstandard, regardless of a raw nomination.

| Text or expression | Positive raw / strict | Clause mutation raw / strict | Appended notice raw / strict | Prefixed copyright raw / strict | Explicit expression validation |
| --- | --- | --- | --- | --- | --- |
| `SHL-0.5` | `SHL-0.5` / - | - / - | `SHL-0.5` / - | `SHL-0.5` / - | valid `SHL-0.5` |
| `SHL-0.51` | `SHL-0.51` / `SHL-0.51` | - / - | `SHL-0.51` / - | `SHL-0.51` / - | valid `SHL-0.51` |
| `CERN-OHL-1.1` | `CERN-OHL-1.1` / - | - / - | `CERN-OHL-1.1` / - | `CERN-OHL-1.1` / - | valid `CERN-OHL-1.1` |
| `CERN-OHL-1.2` | `CERN-OHL-1.2` / - | - / - | `CERN-OHL-1.2` / - | `CERN-OHL-1.2` / - | valid `CERN-OHL-1.2` |
| `CERN-OHL-P-2.0` | `CERN-OHL-P-2.0` / - | - / - | `CERN-OHL-P-2.0` / - | `CERN-OHL-P-2.0` / - | valid `CERN-OHL-P-2.0` |
| `CERN-OHL-W-2.0` | `CERN-OHL-W-2.0` / - | - / - | `CERN-OHL-W-2.0` / - | `CERN-OHL-W-2.0` / - | valid `CERN-OHL-W-2.0` |
| `CERN-OHL-S-2.0` | `CERN-OHL-S-2.0` / - | - / - | `CERN-OHL-S-2.0` / - | `CERN-OHL-S-2.0` / - | valid `CERN-OHL-S-2.0` |
| `TAPR-OHL-1.0` related control | `TAPR-OHL-1.0` / - | - / - | `TAPR-OHL-1.0` / - | `TAPR-OHL-1.0` / - | valid `TAPR-OHL-1.0`; `TAPR-OHL` invalid |
| `SHL-2.0` exception text | - / - | - / - | - / - | not probed | `Apache-2.0 WITH SHL-2.0` valid; bare `SHL-2.0` invalid |
| `SHL-2.1` exception text | - / - | - / - | - / - | not probed | `Apache-2.0 WITH SHL-2.1` valid; bare `SHL-2.1` invalid |

Mutation substitutions: for `SHL-0.5`, `SHL-0.51`, all three CERN 2.0 variants, and both SHL exceptions, `perpetual` → `revocable`; for CERN 1.1 and 1.2, `without limitation in time` → `only for noncommercial use`; for TAPR 1.0, `any legal purpose without limitation` → `noncommercial purposes only`. These change an operative grant or duration. Every replacement was asserted present. Raw classifier rejected these particular clause mutations, but still nominated every available license text after the added restriction lines. The strict adapter rejected all tested restricted documents. This finite result does not prove safety for arbitrary edits or valid variations.

Existing pinned SHL-0.51 positive controls remain independently distinguishable from the SPDX text: CV32E40X `d952cd63bc1b4eb58cd893c28ef8283c781e345e` `LICENSE`, SHA-256 `6527a46225891b976fa94f634f6ee0cd22e1c7129d6f11c5c98c997627625fc7`, and Croc `b301ef4439ab9b55322d2ac31d672fdcc67bc0c6` `LICENSE.md`, SHA-256 `b8c7c1f303fd357d83b6572a0b03157e4e4ab20dade3628146baaeffaed7519e`. Read-only probes of their bundled byte-identical reference files returned raw and strict `SHL-0.51` for both. The accepted checkpoint already documents their static selection; this audit did not run broad pinned collection, simulation, evaluator, or CSV.

## Reproduction and recommendation

Executed from this worktree; probe scripts and downloads were under `/tmp`, and no package was installed:

```sh
git ls-remote https://github.com/spdx/license-list-data.git refs/tags/v3.27.0 'refs/tags/v3.27.0^{}'
# urllib.request.urlopen on commit-pinned json/{licenses,exceptions}.json and text/<ID>.txt;
# hashlib.sha256 of each downloaded byte string, with files saved under /tmp/license_hardware_corpus_3_27
PYTHONPATH=. python /tmp/license_hardware_corpus_probe.py
# separate PYTHONPATH=. python - <<'PY' probe prepended the copyright line to the 8 license texts
```

The temporary script read each text, asserted its mutation substring exists, used `identify_license`, `_verified_document_ids`, and `get_spdx_licensing().parse(value, validate=True, strict=True)`, and printed the matrix above. The SPDX index lookup explicitly checked type and deprecation for all named IDs. The separate copyright probe used the same two matcher calls. Temporary scripts are not committed artifacts; the transformation rules, source commit, file hashes, commands, and observed outputs above define the finite evidence. Classifier results are nominations; expression validation proves identifier and syntax acceptance only, not that an exception applies to a given work.

Recommendation for a future separately reviewed change: only the independently pinned **exact** full texts of `SHL-0.5`, CERN 1.1/1.2 and P/W/S 2.0, plus the already approved SHL-0.51 official and two pinned hardware variants, qualify as candidate full-document references. `TAPR-OHL-1.0` is also an exact-text candidate **under that ID only**, while plan-requested `TAPR-OHL` remains unsupported. Explicit `Apache-2.0 WITH SHL-2.0` and `Apache-2.0 WITH SHL-2.1` are valid declared expressions; exception text alone must stay unresolved. No additional version alias, owner wildcard, Markdown transformation, partial fragment, or modified clause is established. LICENSE-0/1B §4.1 remains open for valid variations and broader family coverage; no production change is made here.
