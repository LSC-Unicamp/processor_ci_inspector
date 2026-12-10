# Inspector reference CSV evaluation

Inspector has two complementary checks:

- `scripts/validate_golden_cases.py` protects a small set of saved legacy label outputs.
- `scripts/compare_reference_csv.py` compares saved Inspector reports with a reviewed, configuration-keyed 202-row reference. It reads reports only; it never invokes Inspector or inspects processor RTL to decide an expected value.

The checked-in `references/expected_filters.csv` is a snapshot of the ProcessorCI workspace's `expected_filters.csv` at the start of Inspector refactoring. Its five populated expectations are `license`, `hdl`, `xlen`, `datapath_organization`, and `superscalar`. The workspace's `license_audit.csv`, `hdl_audit.csv`, `xlen_audit.csv`, `datapath_audit.csv`, and `superscalar_audit.csv` record the provenance and qualifications of those existing values. They are reference evidence, not a claim that every value is correct for every selected variant or that an Inspector mismatch is automatically a detector bug.

The checked-in CSV adds blank columns for the planned GPR layout/count, register-file write topology, temporal pipeline depth, forwarding presence/types, and discovered ISA. **Blank means unreviewed, not false or absent.** Add an expected value only after independently reviewing the selected configuration, its source revision and the relevant evidence. Keep the same configuration key; two parameterized variants need separate rows. Record each new expected value and its source evidence in `references/expected_value_reviews.csv` before treating the cell as a regression gate; record uncertainty in its notes. Do not fill new expectations by copying Inspector's own output. The review log starts with a header because no new module expectations have yet passed that review.

## Compare saved reports

The default report layout is `<reports-dir>/<config>/<config>_labels.json`, with the configuration key as the top-level object key. For example:

```sh
python scripts/compare_reference_csv.py \
  --reports-dir /path/to/inspector-results \
  --json-report /path/to/evaluation/comparison.json
```

Use `--configs CORE_A CORE_B` for a bounded audit. Use `--fail-on-discrepancy` when known report omissions and divergences should fail a CI gate. `--expected-csv` selects a different reviewed snapshot. `--field-map` accepts a JSON object mapping a new CSV column to report paths and a comparison kind, for example:

```json
{
  "custom_property": {
    "paths": ["characterization.custom_property"],
    "kind": "text"
  }
}
```

Supported kinds are `text`, `license`, `hdl`, `integer`, `boolean`, `datapath`, and `confirmed_types`. The built-in paths for future modules are provisional until their output schemas are frozen; update the field map when an output moves. The evaluator already understands the legacy `language`, `bits`, and `pipeline`/`multicycle` shapes where they convey the same measured property. It deliberately does not treat legacy `license_types` as a main-license claim, or an `Undetected` value as a negative result.

The JSON comparison includes the Inspector revision, reference SHA-256, each found report's SHA-256, per-field result and exact report path. Outcomes distinguish `match`, `discrepancy`, `unavailable`, `unreviewed`, `not_applicable`, invalid values, missing reports and invalid reports. Report configuration and field denominators separately. A discrepancy is a review item: check the reference's source evidence, selected variant, Inspector diagnostics, simulation/observation completeness and confidence before changing the expectation or detector. Keep traces and detailed module evidence outside the compact CSV.

## Upgrade and simulation checkpoint

Inspector now pins Cocotb 2.1.0 instead of 1.9.1. The upgrade is verified in an isolated environment against focused GPR, native VHDL Makefile, partial-result and Cocotb result tests, including a real GHDL/Makefile smoke and a separate real Verilator 5.054/Cocotb 2.1.0 smoke. Simulator compatibility remains a separate gate for each native route and internal waveform visibility. Cocotb 2.x changes task cancellation and simulator value types; future GPR/waveform work must retain explicit unknown-bit, array-range and sampling-phase checks. Do not infer waveform parity from package installation alone.
