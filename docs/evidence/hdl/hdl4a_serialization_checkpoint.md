# HDL 4A serialization checkpoint

## Scope

This is a bounded evidence slice of the frozen HDL-4A gate ("Serialize
conventional/generated/ambiguous/missing HDL results, preserve static labels on
failure and test legacy consumer projection/repeatability"). It is **not** full
HDL-4A acceptance: native characterization (HDL-3C) remains open, and no claim
of full output/consumer acceptance is recorded here. The two new artifacts are
`tests/test_hdl4a_serialization.py` and this document; no production code,
existing tests, the frozen ledger/checklist, `src/cocotb_makefile_creator.py`
(owned by the independent NVC worker), or license files changed. All fixtures
are synthetic `core-config/v1` 1.1.0 documents patterned on
`tests/test_hdl_discovery.py`; no pinned CSV rerun and no real GHDL/NVC or
Verilator simulator job is used.

## Serialized static results

The four HDL statuses are saved through `scripts/inspect_static.py` (sorted
compact JSON with a trailing newline; the writer opens the report in mode `x`
and refuses to overwrite an existing report). Each test asserts source-role
separation and the diagnostics retained in the saved JSON:

| Status | Fixture | `main_hdl` | `hdl_status` | `generated_rtl` | Role / method | Diagnostics in `hdl_evidence` |
| --- | --- | --- | --- | --- | --- | --- |
| Conventional | authored `original.v` top + separate `driver.sv` simulation RTL | `Verilog` | `detected` | `false` | `authored_original` / `top_declaration` | `paths`, `top`; `simulation_hdls` keeps `SystemVerilog` in its own role |
| Generated | authored SpinalHDL `Original.scala` + selected `selected.sv` | `SpinalHDL` | `detected` | `true` | `authored_original` / `original_source_framework` | `framework_candidates`; generated RTL never supplies the original label |
| Ambiguous | competing Chisel and SpinalHDL originals | `null` | `ambiguous` | `null` | — | `reason: competing_original_hdl_evidence`, `framework_candidates` map |
| Missing | declared original `build.scala` absent | `null` | `unresolved` | `true` | — | `original_source_errors: {"build.scala": "source_missing"}`, `reason: original_source_analysis_incomplete` |

## Repeatability and stale-label freedom

`characterize_static` is deterministic for identical inputs: a repeated
in-memory run and identical documents at separate paths serialize to
byte-identical saved reports (source paths in the report are relative, and
`effective_job_digest` is path-independent). The CSV comparison report from
`compare_reference_csv.py` contains a `generated_at` timestamp, so the
determinism check targets the saved static report itself, not comparison
output. `inspect_static` additionally refuses to overwrite an existing report
(exercised by the existing `test_static_report_cli_saves_without_overwriting_prior_evidence`);
the new compile-failure fixture shows the neutral CLI replaces every stale
serialized field (`main_hdl`, `hdl_status`, `generated_rtl`, `hdl_evidence`,
`main_license`) and leaves no legacy keys the neutral static result does not
produce.

## Static labels preserved through a bounded compile failure

Using the established fake-frontend pattern from `tests/test_neutral_workflow.py`,
a shell `verilator` stub answers `--version` and exits 7 at the `-cc` compile
step; `src/main.py --input-format neutral` is run as a subprocess. The run ends
with return code 1, and the saved report still carries the static HDL and
license labels (`SystemVerilog`, evidence path `core.sv`, `Apache-2.0`), marks
`simulation.state` as `failed` with the `-cc` invocation recorded, and keeps
`analysis.state` at `partial`. No real compiler runs.

## Legacy consumer projection and the exact gap

The CSV evaluator's `hdl` field uses paths `["main_hdl", "language"]` with
these semantics, each asserted directly against `evaluate()`:

- `main_hdl`-first: when both keys are present, `main_hdl` wins.
- Fallback only when the `main_hdl` key is **absent**: a legacy report with
  only `language` matches through the fallback.
- An explicitly null `main_hdl` is a present value: the field is `unavailable`
  and there is **no** fallback to `language`.

The legacy language producer chain is exercised without production edits:
`identify_language` over a flat source tree yields `SystemVerilog`, and the
pure writer `generate_labels_file` saves a legacy-shaped report (`language`,
no `main_hdl`/`hdl_status`) that `evaluate()` then matches through the
fallback.

**Recorded gap:** the neutral static report (`characterize_static` /
`inspect_static`) carries no `language` key. The legacy `language` projection
is produced only by `identify_language` on the flat-config CLI path, not by
the neutral output, so a neutral report alone cannot be projected onto the
legacy `language` consumer field. This is recorded as a gap; it is deliberately
not written as a passing test treating the absence as an acceptance
requirement.

## Commands and results

```sh
PYTHONDONTWRITEBYTECODE=1 python -m pytest -q tests/test_hdl4a_serialization.py
# 8 passed in 0.68s
PYTHONDONTWRITEBYTECODE=1 python -m pytest -q \
  tests/test_hdl4a_serialization.py tests/test_hdl_discovery.py \
  tests/test_neutral_workflow.py tests/test_reference_csv_comparison.py
# 37 passed in 3.89s
```

## Limits

- Validation used the system Python 3.13.2 interpreter (pytest plus the
  `licenseclassifier`/`license_expression` dependencies). The pinned
  `/tmp/inspector-hdl3a-cocotb-210` venv lacks `licenseclassifier` and cannot
  collect `tests/test_hdl_discovery.py`; this is a pre-existing environment
  limit, not a regression introduced here.
- Remaining dependencies for full HDL-4A closure: HDL-3C native
  characterization, and the neutral-output legacy `language` projection gap
  recorded above.

## Later gate disposition

The consumer audit and focused projection tests in `d1b5bc1` establish the
neutral `main_hdl` / legacy `language` migration under the original HDL-4A
criterion. This earlier checkpoint remains the serialization evidence; the
frozen ledger now records HDL-4A Accepted. HDL-4B and M2-OBS remain separate.
