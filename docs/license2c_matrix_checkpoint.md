# LICENSE-2C finite classification matrix checkpoint

Date: 2026-12-10. Base: accepted `460b98b` on branch
`gabcro/inspector-license2c-matrix`. This is the finite synthetic
classification matrix required by the original License plan §7.1 under the
fixed 21-gate ledger (`docs/active-m1-m2-freeze-ledger.md`). It adds no new
gate and does not close `LICENSE-2C`; the full LICENSE-0/1B corpus remains
unresolved, so `LICENSE-2C` stays open.

## Matrix construction

`tests/test_license2c_matrix.py` exercises the real `discover_licenses`
pipeline end to end, one test per original §7.1 row (19 cases; the three
explicit-expression rows are parameterized). There is no monkeypatched
classifier or document adapter in the new file:

- Rows that need configuration use authentic neutral `core-config/v1`
  1.1.0 documents resolved through `load_inspector_inputs` and
  `discover_direct_hdl` (frontend/verilator request metadata only). No
  simulation, compilation, or HDL execution runs anywhere in the file.
- Document-text expectations stay within the approved pinned full-text
  families of `src/license_text_reference/` recorded in
  `docs/license_strict_verifier_checkpoint.md` (`mit.txt`,
  `spdx-MIT.txt`, `apache-2.0.txt`, `spdx-Apache-2.0.txt`,
  `spdx-BSD-2-Clause.txt`), so the strict whole-document verifier runs for
  real. The modified-MIT row appends a substantive restriction to the pinned
  `mit.txt`; the raw classifier still nominates `MIT` from the partial match
  and the pinned-text verifier rejects it.
- Explicit SPDX declarations in source headers use any valid identifier,
  including IDs outside the pinned document families (`GPL-3.0-only`,
  `GPL-2.0-only`), which the existing explicit-expression path supports.

## Row coverage and outcomes

All 19 original rows pass with the unchanged `src/license_discovery.py`:

| Plan §7.1 row | Outcome |
| --- | --- |
| Root `COPYING` MIT only | `MIT` inferred from `root_license_document`; no other licenses |
| Core Apache-2.0 plus test GPL-3.0-only declarations | Main `Apache-2.0` from `top_source_spdx`; `GPL-3.0-only` separate |
| MIT root versus explicit Apache component | Main `Apache-2.0` from `component_license_document`; `MIT` listed separately |
| Vendor-heavy configured dependencies (4:1) | Explicit processor license stays main; vendor `GPL-3.0-only` listed separately; count never votes |
| Two scoped monorepo configurations | Each config selects its own component document; other recognized expressions retained; deterministic reruns |
| Explicit `MIT OR Apache-2.0` / `MIT AND Apache-2.0` / `Apache-2.0 WITH SHL-2.1` | Each preserved as one expression, `detected`, never split or reinterpreted |
| Two independent texts, no relationship declaration | Ambiguous with both candidate IDs; no invented operator |
| Valid top/header-only evidence, no document | `MIT` detected from `top_source_spdx`; scan complete |
| Header-only unrelated repository source | Inventory only; never promoted to main, with or without a stronger top declaration |
| Modified MIT with substantive restriction | `unrecognized`; raw classifier nomination does not become an ID |
| Conflicting explicit processor declarations | Main null, `ambiguous`, sorted `main_candidates` retained |
| Unrecognized relevant document | `unrecognized`; a valid top declaration still resolves main while the gap stays disclosed |
| No licensing evidence | Main null, `undetected`, scan complete |
| Unreadable document among readable documents | Readable `MIT` result retained; `scan_complete` false; `unreadable_paths` disclosed |
| Generated RTL without header, original component declaration | Original component document supplies main; header-less generated sources contribute nothing invented |
| Missing config or unavailable top-module path | Repository-level `MIT` retained; `scope_basis`/`scope_directories` disclose the reduced scope |
| Same expression repeated in many documents | Deduplicated stable summary; no duplicate candidates |

Cross-cutting requirements are asserted within the rows: no source-count
voting (the 4:1 vendor row and the monorepo rows), no invented expression
(independent texts, modified MIT, generated sources), the main/other evidence
tiers (top declaration over scoped documents over README over inventory, with
repository headers never selecting main), and honest scan completeness
(clean rows complete; the unreadable-document row incomplete).

## Verification

- `python -m pytest -q tests/test_license2c_matrix.py` — **19 passed**.
- Focused license suite `python -m pytest -q tests/test_license2c_matrix.py
  tests/test_license_discovery.py tests/test_license_headers.py
  tests/test_license_text_adapter.py` — **91 passed**.
- Bounded repeatability: every row asserts a second identical
  `discover_licenses` call on the same inputs, and the matrix file was run
  twice as separate processes with identical results (`19 passed` both
  times).
- `src/license_discovery.py` is unchanged; the two failures during matrix
  development were test-side issues (a missing header newline in the local
  source helper, and an incorrect scope expectation for a declared top), not
  classification bugs. No source correction was demonstrated, so none was
  made, and no pinned Ibex/VexRiscv/CV32E40X/NEORV32/Croc selection was
  recomputed: source behavior did not change. The 202-row CSV evaluator was
  not rerun because no affected pinned saved report exists.

## Limits

This is finite synthetic matrix evidence for the §7.1 rows only. It does not
claim collection-wide accuracy, does not cover license families or
document variations outside the pinned reviewed texts (deliberately
unresolved per the strict verifier coverage limit), and is static evidence
classification, not a simulation, waveform, or legal determination.
`LICENSE-2C` remains open until the full LICENSE-0/1B corpus is resolved;
`LICENSE-3A`/`LICENSE-3B` remain gated on it.
