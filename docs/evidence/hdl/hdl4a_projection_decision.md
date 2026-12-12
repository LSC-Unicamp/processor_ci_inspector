# HDL-4A legacy projection decision

## Decision

The consumer migration is explicit and safe at Inspector commit `71a46f5`.
Neutral reports use `main_hdl`; legacy flat-config reports retain `language`.
No neutral `language` copy is needed, and `src/main.py` is unchanged. A copy
would invite a second, potentially conflicting original-HDL claim, especially
when `main_hdl` is explicitly null. The earlier checkpoint's missing neutral
`language` key is an observed schema difference, not a demonstrated consumer
failure.

## Source and consumer evidence

- The original `inspector_hdl_discovery_refactoring_plan.md`, section 5 and
  HDL 4A, permits retaining **or migrating** `language` according to a
  consumer audit and calls for an explicit projection test. It does not require
  both keys in every report.
- `src/main.py` calls `identify_language` and writes `language` through
  `generate_labels_file` on the default legacy CLI path. The neutral path
  initializes a new report and updates it from `characterize_static`, which
  writes `main_hdl`, `hdl_status`, `simulation_hdls`, `generated_rtl`, and
  `hdl_evidence`; it clears stale legacy keys. Its failure writer retains
  those static values while marking the simulation failed.
- `scripts/compare_reference_csv.py` maps the reviewed `hdl` column to
  `main_hdl` followed by `language`. `observed` falls back only if the first
  key is absent; a present null stays unavailable. The comparison output
  records the selected `report_path`, making migration observable.
- `scripts/validate_golden_cases.py` compares a legacy `language` public
  field. Its `run_core` invokes `src/main.py` without `--input-format`, whose
  default is `legacy`; this consumer still receives the legacy shape.
  `scripts/inspect_static.py` writes neutral static results, and its consumer
  is the CSV evaluator. A repository search found no neutral report reader
  that requires `language`.
- `src/neutral_workflow.py` calls `discover_source_hdl` using original and
  simulation source roles. `src/hdl_discovery.py` identifies authored
  SpinalHDL independently from selected SystemVerilog simulation RTL, and
  keeps uncertainty as a null `main_hdl` with an explicit status.

## Bounded acceptance

`tests/test_hdl4a_legacy_projection.py` exercises four saved report shapes:
legacy language only, neutral main HDL only, both keys with main HDL taking
precedence, and explicit null with no fallback. It also saves a generated
SpinalHDL original with SystemVerilog simulation RTL twice and compares
serialized bytes. A neutral CLI run with a missing frontend confirms that
the original static label survives failure and stale `language` is removed.
The earlier `tests/test_hdl4a_serialization.py` covers conventional,
generated, ambiguous, and missing-source results, deterministic output,
and a controlled compile failure.

Command run from this worktree:

```sh
PYTHONDONTWRITEBYTECODE=1 python -m pytest -q tests/test_hdl4a_legacy_projection.py tests/test_hdl4a_serialization.py tests/test_reference_csv_comparison.py tests/test_neutral_workflow.py
# 25 passed in 4.07s
```

The original HDL-4A bounded output and compatibility acceptance criterion is
met by this evidence together with the earlier serialization checkpoint.
This is not an HDL-4B pinned collection evaluation or a new native simulator
run. The original plan's broader route and framework documentation is spread
across `docs/hdl_discovery_checkpoint.md` and the native HDL checkpoints;
this decision does not alter the frozen supervisor status.
