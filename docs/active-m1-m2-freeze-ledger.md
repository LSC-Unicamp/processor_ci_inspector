# Inspector active M1/M2 gate ledger — frozen

Prepared and approved on 2026-12-10 by the [main-coordinator freeze decision](/home/gabcro/Code/Processor_CI/coordination/inspector-m1-m2-freeze-approval-2026-12-10.md)
after review of `aa8bcbc`. The fixed requirements are
the [master plan](/home/gabcro/Code/Processor_CI/processor_ci_inspector_refactoring_plans/inspector_master_refactoring_plan.md)
§§4–6 and its linked [License](/home/gabcro/Code/Processor_CI/processor_ci_inspector_refactoring_plans/inspector_license_discovery_refactoring_plan.md)
and [HDL](/home/gabcro/Code/Processor_CI/processor_ci_inspector_refactoring_plans/inspector_hdl_discovery_refactoring_plan.md)
§6 subphases. This ledger reconciles work already underway; it adds no
functional requirement. Status and evidence may change after review, but the
**denominator stays 21**: M1 has the master's neutral input/static-preservation
requirement (`M1-INPUT`), the original eight `LICENSE` and six `HDL` 0–2
gates; M2 has the original five `HDL` 3–4 gates and the master's single
shared live/waveform observation requirement (`M2-OBS`). The checklist is an
evidence view, not another gate list. Parent M1/M2 close only when their
respective rows meet their stated acceptance.

On 2026-12-10 the user amended the `HDL-3C` acceptance criterion to require
the pinned F03x core to reach normal native simulation successfully. This
changes that one criterion, without changing the 21-gate denominator. Dynamic
GPR/datapath and independent program-result characterization remain recorded
as later module work rather than conditions for `HDL-3C` acceptance.

`Accepted` means the named original gate has reviewed, committed evidence.
`Open` means an original criterion remains unproven; accepted increments in
that row are retained. `Pending` means dependent work has not begun. A
blocked tool or wrapper is recorded in its existing row, not turned into a
new phase. Gates sharing files integrate serially; independent M1 static and
M2 infrastructure work may overlap after M0. Implementation assignments
must map to one of these fixed IDs and leave this denominator unchanged.

| Fixed ID | Original deliverable and finite acceptance | Depends on | Status and accepted evidence / remaining criterion |
| --- | --- | --- | --- |
| `M1-INPUT` | Master §3/§6 resolved neutral `core-config/v1` input and explicit legacy compatibility path; static HDL/License results survive input, compile, simulation and watchdog failures with actual effective job and frontend argv recorded. | M0 contract | **Accepted.** `830c715` and `docs/neutral_input_checkpoint.md`: normal neutral Ibex simulation passed under Cocotb 2.1.0/Verilator 5.054, and focused failure fixtures retained static labels and diagnostics. The no-flag CLI remains legacy under the documented paired-caller migration decision. |
| `LICENSE-0` | Reproducible baseline, consumer map, selected offline text and expression libraries passing the required standard, hardware and modified-text corpus. | M0 neutral baseline | **Accepted under the original finite §4.1 gate.** Baseline `830c715`, pinned offline `licenseclassifier==2026.10.0`/`license-expression==30.4.4`, and legacy/neutral consumer map are documented in `docs/license0_acceptance.md`. Exact standard and reviewed complete variants including BSD-3-Clause (`81409f4`, `4272294`), self-contained GNU declaration/body-pair fixtures (`5a268fb`, `54b9b80`), hardware IDs and exceptions (`789aa87`), and fail-closed modified-text controls passed 229 focused static tests with no skips. Four pinned neutral main selections and one Croc direct selection were unchanged; the earlier four-report CSV had 8 static matches, 0 discrepancies, 12 unavailable and 28 unreviewed fields. General matcher variation/semantic safety is not claimed; unreviewed text remains unresolved. |
| `LICENSE-1A` | Bounded deterministic Python document traversal; synthetic alternative/nested names, exclusions, symlinks, stable order and read-failure continuation. | `LICENSE-0` input baseline | **Accepted.** Neutral discovery at `830c715` and focused discovery fixtures establish the bounded traversal; `docs/license_discovery_checkpoint.md` records limits. This does not accept text matching. |
| `LICENSE-1B` | Thin offline library adapters preserve explicit SPDX operators/versions/exceptions and leave unrelated or substantively modified text unresolved. | `LICENSE-0` library decision | **Accepted against the pinned finite corpus.** Full-document verifier `b9fe77e`/`94a2fb6`, exact standard/hardware references `81409f4`/`4272294`, GNU declaration fixtures `5a268fb`/`54b9b80`, and hardware ID/exception fixtures `789aa87` pass the combined 229-test static corpus without skips. The previously reproduced MIT copyright-line false positives and Croc SHL document miss are resolved; independent documents remain separate, invalid and unrelated text unresolved, and explicit operators, versions and exceptions intact. See `docs/license_m1_acceptance.md`. Arbitrary unreviewed renderings fail closed, GNU body-only election is not inferred, and bare TAPR-OHL is unsupported; these are documented coverage limits, not claims of general semantic recognition. |
| `LICENSE-2A` | Bounded source-header, README and unconfigured repository evidence with the plan's HDL, generator, invalid-expression, header-only and irrelevant-mention fixtures. | `LICENSE-1A`; explicit declarations use `LICENSE-1B` parser | **Accepted.** `a6dd1b5`, `4b95768`, `68b9119`, `4ce4802`; 52 focused tests after the final inventory bound. Four pinned static reports gave 8 CSV matches, 0 discrepancies, 12 unavailable, 28 unreviewed fields, not simulation. |
| `LICENSE-2B` | Configuration-scoped processor/component evidence; two monorepo configurations, missing/generated paths and vendor-heavy source counts behave as specified. | `LICENSE-2A`; neutral effective job | **Accepted.** `382797c`, 55 focused tests; four pinned main selections unchanged except scope diagnostics. |
| `LICENSE-2C` | Deterministic main/other evidence tiers and the §7 classification matrix, including modified MIT unresolved, conflict and repeatability. | `LICENSE-1B`, `LICENSE-2B` | **Accepted.** Tier/conflict policy `c1bc39b`/`bd934d6` and the real-discovery 19-row §7.1 matrix `f2829a0` pass in the combined 229-test corpus; the `LICENSE-1B` dependency is accepted for its finite pinned corpus. Main and other evidence are deterministic, modified MIT remains unresolved, and separate documents do not create an expression. See `docs/license_m1_acceptance.md`; no repository-wide accuracy claim. |
| `LICENSE-3A` | Serialize compact/legacy results and retain license evidence through config fallback and simulation failure, with bounded consumer tests. | `LICENSE-2C`; neutral workflow | **Accepted.** `cec6fe3` preserves first-seen legacy `license_types` order across hash seeds, serializes compact labels deterministically, and retains license evidence through configured-source and fake frontend failures; the CSV consumer boundary is explicit. The accepted `LICENSE-2C` dependency is met, and a current focused rerun passed 12/12 (`tests/test_license3a_serialization.py`, `tests/test_neutral_workflow.py`). See `docs/license_m1_acceptance.md`; no real simulator or pinned CSV comparison is claimed. |
| `LICENSE-3B` | Once after integration, reproducible representative then accessible pinned license-only comparison: coverage, accuracy against reviewed references, errors, runtime and stable repeat; no unexplained regression. | `LICENSE-3A`; safe `LICENSE-1B/2C` | **Accepted under the original gate.** `docs/license3b_comparison.md` and `docs/license3b_acceptance_review.md` pin the one-time 202-config pass over 176 checkout HEADs, independent survey/current byte identity `8d83db6`, old/new coverage, zero post-projection evaluation errors, runtime and eight-key bounded semantic repeat. Seven of seven locally reviewed resolvable representatives select the expected main; Rocket Chip remains excluded. Post-acceptance `docs/license3b_remaining_safe_review.md`, `docs/license3b_56_followup_review.md` and `docs/license3b_54_followup_review.md` document exact-text corrections and four pinned notice selections via affected-key reruns, retaining reference/scope limits. Current merged audit-reference agreement is 122/173 with 51 explained differences (49 unresolved mains, two selected-expression disagreements at `airisc_core_complex` and `dv-cpu-rv`); this is not legal accuracy. No full collection rerun, general matcher claim or exhaustive additional-license claim. |
| `HDL-0` | Written schema/consumer/conversion/routing/tool baseline with pinned representative commands and explicit native-tool/wrapper limitations. | M0 | **Accepted.** `docs/neutral_input_checkpoint.md`, `docs/hdl_discovery_checkpoint.md`, `830c715`; pinned Cocotb 2.1.0, Verilator 5.054, GHDL 6.0.0. NVC was unavailable at baseline and is now installed as 1.23.1; `e5b4ff9` records its bounded native feasibility run. |
| `HDL-1A` | Preserve authored versus ordered simulation source roles and metadata across direct/generated, missing/duplicate and legacy cases. | `HDL-0`; neutral v1.1 effective job | **Accepted.** Existing neutral input, HDL discovery and normal-workflow fixtures cover dictionary entries, selected order/library metadata, absent/empty and duplicate authored paths, direct/generated roles, and missing prepared RTL retaining authored evidence. Focused integrated run passed 26/26; see `docs/hdl_discovery_checkpoint.md`. No source or pinned report changed. |
| `HDL-1B` | Build routing follows actual selected compile inputs, not main original HDL; targeted Verilog, SystemVerilog, generated, VHDL and unresolved routes retain working behavior. | `HDL-1A` | **Accepted.** `e6884c7` adds generated-framework and unresolved-original routing fixtures to the existing neutral/legacy route coverage; selected compile RTL and resolved frontend determine actual Verilator or legacy Icarus/Verilator argv, independent of the original static label. The affected-file run passed 27 tests and 4 subtests under Cocotb 2.1.0; no source routing change was needed. Legacy CLI default remains flat pending paired caller migration. |
| `HDL-2A` | Top declaration recognition handles language/case, comments, strings, multiline declarations, duplicates and missing tops without replacing processor top with dependency/wrapper. | `HDL-1A` | **Accepted.** Existing direct top tests plus two focused multiline/instantiation and VHDL wrapper decoy fixtures in `8c184dd` cover the original §6 set; `tests/test_hdl_discovery.py` passed 18/18. The parser is unchanged. Pinned Ibex static HDL matched its reviewed reference; no new CSV report or simulation was needed. |
| `HDL-2B` | Bounded authored Chisel/SpinalHDL, Bluespec and supported Python recognition with negatives, ambiguity and generated-top independence. | `HDL-1A`, `HDL-2A` | **Accepted.** `830c715` focused framework fixtures and four pinned static reports: 8 CSV matches, 0 discrepancies, 12 unavailable dynamic and 28 unreviewed fields. |
| `HDL-2C` | LOC-free source-role classification, separate original/simulation HDLs and deterministic direct/generated/ambiguous/missing results unaffected by dependency size/order. | `HDL-2A/2B` | **Accepted.** `417704b`, legacy route correction `e059c9a`; 26 focused tests, one simulator smoke deselected. Five pinned static reports: 10 matches, 0 discrepancies, 15 unavailable, 35 unreviewed fields. |
| `HDL-3A` | Native VHDL routing preserves actual ordered sources, libraries, standard, generics and flags; installed GHDL/NVC synthetic wrapper fixture exercises elaboration, clock/reset and memory; missing wrapper fails explicitly. | `HDL-1B` | **Accepted for installed GHDL and NVC.** Ordered multi-library analysis and two-fetch clock/reset/memory fixture `c97623a`, `ab8f4b9`, `8a94b21` passed under GHDL 6.0/Cocotb 2.1.0, including a missing-wrapper negative. Direct-forwarding generic routing `7c9f94a`/`2e1ce27` passed 2/2 focused tests after correction: captured `-gWIDTH=9` and caller `--wave` reached run argv, and Cocotb observed 9 rather than 4; existing neutral Makefile tests passed 8/8. NVC 1.23.1/Cocotb 2.1 temporary feasibility `e5b4ff9` and production neutral Makefile routing `c54f969` passed the synthetic ordered-library, generic and two-fetch fixture; supervisor focused rerun passed 18/18. Normal neutral CLI entry `81dc988` reached native NVC analysis with captured argv and retained VHDL static labels on a controlled failure; supervisor focused rerun passed 13/13, one native fixture deselected. Pinned real-core partial observations belong to `HDL-3C`, not this synthetic gate. |
| `HDL-3B` | Remove conversion after applicable native gate; static audit and targeted tests show explicit native failure and unaffected Verilog routes. | `HDL-3A` | **Accepted.** `078908e` removed legacy GHDL synth-to-Verilog call sites, generated Verilog references and conversion-only repair helpers; `638dacc` preserved caller run options and preflight order. Missing native wrapper and unsupported simulator cases retain static labels and fail before compilation; direct and generated Verilog Makefile routes remain. Post-review focused tests passed 9/9 with two subtests, and one bounded native GHDL smoke passed. NVC's production native route was subsequently accepted under `HDL-3A`; no conversion fallback was reintroduced. |
| `HDL-3C` | Pinned F03x VHDL core reaches normal neutral native simulation with the checked Wrapper artifact, ordered sources and selected generic; a bounded Cocotb test completes without simulator or harness error, static HDL evidence survives, and unavailable dynamic fields are reported explicitly. | `HDL-3A`; compatible Wrapper bridge | **Accepted under the user-amended criterion.** Normal GHDL 6.0/Cocotb 2.1.0 run `1607d5b` with reviewer assertions `4efbc4c` analyzed nine pinned sources, passed its fixed Cocotb test with `-gPIPELINED_WISHBONE=true`, and retained the static VHDL result. Checked Wrapper SHA-256 `a7c6dec6…71a575` is identical to the accepted public Wrapper artifact (`b7555a9`). Standalone GHDL/NVC fetch/store/readback oracle runs `4af0a23`/`ebfc3dc` support native feasibility. Normal-route program-result and GPR/datapath characterization remain partial and are deferred to the later module refactor; they are outside this amended gate. |
| `HDL-4A` | Serialize conventional/generated/ambiguous/missing HDL results, preserve static labels on failure and test legacy consumer projection/repeatability. | `HDL-2C`, `HDL-3A/3C` | **Open.** Bounded checkpoint `3d55884` saved conventional/generated/ambiguous/missing neutral static reports with source-role diagnostics, byte-identical repeatability and static labels after a fake compile failure; main_hdl-first/legacy-language CSV fallback was exercised. Supervisor focused run passed 37/37. Neutral reports still omit the legacy `language` key, so explicit consumer migration/projection remains before full output acceptance; the amended HDL-3C simulation gate is accepted. No pinned CSV or real simulator ran in this slice. |
| `HDL-4B` | One final pinned HDL evaluation with reviewed denominators, changed/unresolved classes and representative native plus Verilog routes; no conversion fallback or unexplained regression. | `HDL-4A`, `HDL-3B/3C` | **Pending.** Existing four/five-row static comparisons are checkpoint evidence, not a collection or native integration pass. |
| `M2-OBS` | Master §4/§6 shared indexed live/wave observations carry timestamp, sampling phase, known mask, source identity and visibility; measure FST/GHW parity, choose format/fallback from evidence. | M0 event convention; simulator capture; Wrapper signals | **Open.** GHW capture `327ef21` and unit audit `5da144e` show external resolution metadata is required; FST capture `aacf7d0` matches two synthetic ReadOnly checkpoints but needed scratch `--trace-fst` injection. GHW identity/phase audit `5765eba` maps one array/record fixture, preserves unknown `U` values, and shows that installed `ghwdump` output omits a Cocotb-visible delta transient. Saved-FST reader audit `1256d21` confirms distinct port IDs, two-state all-known values and timestamp-only converted output; shared source/alias mapping, phase semantics, unknown handling, selected reader and fallback remain unverified. |

## Boundaries and validation

Recent evidence against existing fixed IDs (no denominator change):

- `LICENSE-0`/`LICENSE-1B`: `81409f4` adds twelve SPDX v3.27.0
  commit-pinned complete texts to the strict verifier. Canonical positives and
  fixed semantic negatives pass; reviewer added a precise Creative Commons
  tail regression and the focused License set passed 144 tests. Reviewed
  complete-text variation and BSD-3-Clause addition `4272294` then passed
  182 focused tests with the matched semantic negatives still unresolved.
  GNU declaration fixtures `5a268fb`/`54b9b80` and hardware-ID fixture
  `789aa87` complete the finite §4.1 corpus, with 229 focused tests passing
  and no skips. The corrected plan requires exact `TAPR-OHL-1.0`; bare
  `TAPR-OHL` stays unsupported. The finite `LICENSE-1B` corpus and dependent
  `LICENSE-2C` 19-row §7.1 matrix are now accepted; unreviewed text variation
  stays unresolved under the documented fail-closed boundary.
- `HDL-3C`: the amended normal F03x simulation criterion is accepted. The
  normal GHDL/Cocotb run `1607d5b`/`4efbc4c` completed its fixed test with
  pinned checked Wrapper bytes, ordered sources and the selected generic;
  static VHDL evidence was retained. Standalone GHDL/NVC oracle runs remain
  supporting evidence. The normal report's missing GPR/datapath fields,
  incomplete program-result evidence and authored NVC flag equality are
  documented limitations for later module work, not remaining `HDL-3C`
  conditions. The bounded startup and bank audits `ab1bdd3`/`564717f`
  preserve those diagnostic limits without implying architectural results.

- The no-flag CLI remains legacy until callers explicitly migrate; neutral
  `core-config/v1` 1.1.0 remains supported, and the reviewed wrapper-local
  generic route uses schema 1.2.0. Source order, per-file VHDL
  libraries, generics, flags and actual frontend argv must survive every
  routing change. Wrapper owns bridge compatibility; Inspector records missing
  wrappers and does not patch prepared cores or silently convert VHDL.
- `LICENSE-1B`, `LICENSE-2C` and `LICENSE-3A` are accepted for their original
  finite fixtures. The previously demonstrated MIT false positives now fail
  closed for their pinned texts; arbitrary unreviewed license renderings do
  not gain a standard ID. GHW/FST reader and phase uncertainty stays within
  `M2-OBS`, not an added parser phase.
- Apply risk-based focused tests to changed behavior, reuse unchanged credible
  evidence, and run the 202-row evaluator only for affected pinned reports.
  Report matches, discrepancies, unavailable and unreviewed separately;
  static matches never prove simulation or waveform behavior. Broad License
  and HDL comparisons remain the original `LICENSE-3B` and `HDL-4B` gates.
