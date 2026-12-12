# LICENSE-0/1B hardware identifier checkpoint

Date: 2026-12-10. Base: accepted `183c515`. Scope: the finite hardware identifier and exception portion of [the frozen License plan §4.1](/home/gabcro/Code/Processor_CI/processor_ci_inspector_refactoring_plans/inspector_license_discovery_refactoring_plan.md). This checkpoint adds only [the focused fixture](../../../tests/test_license_hardware_id_corpus.py); it makes no production matching change. The results describe static classification, not simulation or legal effect.

## Provenance and fixture

The fixture reads the already bundled complete `src/license_text_reference/spdx-<ID>.txt` files. As recorded in [the hardware audit](license_hardware_corpus_audit.md) and [the exact corpus extension](license_exact_corpus_extension.md), the byte source is SPDX `license-list-data` annotated tag `v3.27.0` (tag object `60e0de29cbcf3e83bf9d5e299972a1969516d918`, peeled commit `d46e94e2c78ceede1cfc63cfa0396472d2798d4c`). The audited `json/licenses.json` SHA-256 is `157789ba91984aecba5c67b84168dbbd41a235b910a7569aa64bf42a88b24290`; `json/exceptions.json` is `650f497016c3a979ec4062067625aedfc10211220abb3b587ca1fb05a22c34eb`. All eight license files are rechecked against their audited SHA-256 values in the test before calling the real `_document_ids` and `discover_licenses` functions.

| Complete license text | SHA-256 | `_document_ids` and root `main_license` |
| --- | --- | --- |
| `SHL-0.5` | `e6e27c5b0e01fadc487f39caa237935b7365891bde56b6962188846f1eec6ad2` | `SHL-0.5` |
| `SHL-0.51` | `3a8703a66bc3ac9a0c001549499b2528b01bc0e5a12c6fd968f7551e5b320448` | `SHL-0.51` |
| `CERN-OHL-1.1` | `6d1ef4fa73531fc09cb7e8dbe6d0f11dee648d3d219182f33bfd8eec9dc15f8f` | `CERN-OHL-1.1` |
| `CERN-OHL-1.2` | `e5d8c837f87ce76c91e5595e71e55e6f25595fb406617563dfe15453ec5e97c3` | `CERN-OHL-1.2` |
| `CERN-OHL-P-2.0` | `eeecc593866fa1c3b80189c7e3dc0ceb77740557fa92f81771f891cc54c579cb` | `CERN-OHL-P-2.0` |
| `CERN-OHL-W-2.0` | `c1432111d0aeefc9d1ced8105d2d4ed07d5dcb1fd43abb5d4616c4f9ef96e08f` | `CERN-OHL-W-2.0` |
| `CERN-OHL-S-2.0` | `d6475a84171f0cf7ff52667dea714df268fc65cea42f0bf328b0b70d4cd0ebab` | `CERN-OHL-S-2.0` |
| `TAPR-OHL-1.0` | `b388f10f05822629ebd5c9b0779d3043d1a94e7e88ce7bb6b2cf6a098dc012ba` | `TAPR-OHL-1.0` |

The complete official exception texts are embedded as compressed test data, with the original bytes verified against SHA-256 `0d4bb5faca4b9bb1b22a56369bc7f3380a8ee5a2d228f0ebcd2fe95d8b10a62f` (`SHL-2.0`) and `6fa7fc99563ae8b86d910c33820be9af08052b7c527bd61d5661b0c2cbd623e9` (`SHL-2.1`). They are the audited `text/<ID>.txt` downloads from the same SPDX commit. There is no network access during the test.

## Outcomes

- Each complete license document resolves to exactly its versioned SPDX ID. A root `LICENSE` selects that ID as `main_license`, with `license_status=inferred` and no `other_licenses`.
- The real source-header parser preserves each of those eight explicit IDs. It also preserves the exact declarations `Apache-2.0 WITH SHL-2.0` and `Apache-2.0 WITH SHL-2.1`; the real SPDX expression parser validates both. Each complete exception text alone returns no document license ID. Bare `SHL-2.0`, `SHL-2.1`, and the unsupported unversioned `TAPR-OHL` fail expression validation; a bare `TAPR-OHL` header is invalid and yields no main license.
- For every hardware license, a substitution in an operative grant or duration clause and an appended `No commercial use is permitted.` restriction return no document ID. Discovery records a present but unresolved `LICENSE` as `license_status=unrecognized`, with `LICENSE` in `unrecognized_paths`.
- A configured `rtl/cpu.sv` top declares `Apache-2.0 WITH SHL-2.1`, while an unrelated `vendor/ip/LICENSE` contains the complete TAPR-OHL-1.0 text. The consumer returns the top expression as `main_license` (`detected`), `TAPR-OHL-1.0` in `other_licenses`, `rtl/cpu.sv` as the main evidence path, and `top_declaration` as the scope basis.

Focused command: `PYTHONDONTWRITEBYTECODE=1 python -m pytest -q tests/test_license_hardware_id_corpus.py` → **28 passed**. `git diff --check` passed. This is a static, bounded fixture; no broad CSV evaluator was run because the pinned saved report fields are unchanged.

**Disposition:** The finite hardware-ID and exception portion of LICENSE-0/1B §4.1 is met for the exact texts and declarations above. The wider frozen LICENSE-0/1B gate remains open for valid text variations, GNU version-expression semantics, common and Creative Commons families, and broader consumer coverage. Exact-text acceptance does not establish safety for arbitrary modifications or a legal conclusion about an exception's applicability.
