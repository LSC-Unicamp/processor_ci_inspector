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
| `LICENSE-0` | Reproducible baseline, consumer map, selected offline text and expression libraries passing the required standard, hardware and modified-text corpus. | M0 neutral baseline | **Open.** Baseline/dependencies are recorded at `830c715`; bounded corpus/guards `c370410`, `70ddbfa`, `27bd7f7` and comparison `51e91e3` show two well-formed copyright-line mutations still misidentified as MIT and a Croc SHL-0.51 Markdown miss. No safe general strict verifier was demonstrated. |
| `LICENSE-1A` | Bounded deterministic Python document traversal; synthetic alternative/nested names, exclusions, symlinks, stable order and read-failure continuation. | `LICENSE-0` input baseline | **Accepted.** Neutral discovery at `830c715` and focused discovery fixtures establish the bounded traversal; `docs/license_discovery_checkpoint.md` records limits. This does not accept text matching. |
| `LICENSE-1B` | Thin offline library adapters preserve explicit SPDX operators/versions/exceptions and leave unrelated or substantively modified text unresolved. | `LICENSE-0` library decision | **Open.** Accepted guards `c370410`–`27bd7f7` reject the tested outside-span edits. Reproduced inside-match MIT false positives at `51e91e3` prevent the original modified-text criterion; no production matcher switch is approved. |
| `LICENSE-2A` | Bounded source-header, README and unconfigured repository evidence with the plan's HDL, generator, invalid-expression, header-only and irrelevant-mention fixtures. | `LICENSE-1A`; explicit declarations use `LICENSE-1B` parser | **Accepted.** `a6dd1b5`, `4b95768`, `68b9119`, `4ce4802`; 52 focused tests after the final inventory bound. Four pinned static reports gave 8 CSV matches, 0 discrepancies, 12 unavailable, 28 unreviewed fields, not simulation. |
| `LICENSE-2B` | Configuration-scoped processor/component evidence; two monorepo configurations, missing/generated paths and vendor-heavy source counts behave as specified. | `LICENSE-2A`; neutral effective job | **Accepted.** `382797c`, 55 focused tests; four pinned main selections unchanged except scope diagnostics. |
| `LICENSE-2C` | Deterministic main/other evidence tiers and the §7 classification matrix, including modified MIT unresolved, conflict and repeatability. | `LICENSE-1B`, `LICENSE-2B` | **Open.** Tier/conflict policy and scoped README correction `c1bc39b`, `bd934d6` passed 65 focused tests; the inherited modified-MIT false positives leave the original matrix incomplete. No invented expression or count vote is accepted. |
| `LICENSE-3A` | Serialize compact/legacy results and retain license evidence through config fallback and simulation failure, with bounded consumer tests. | `LICENSE-2C`; neutral workflow | **Open.** Neutral static-on-failure and serialization fixtures exist at `830c715`/`a6dd1b5`; full legacy `license_types` and fallback acceptance is not yet recorded. |
| `LICENSE-3B` | Once after integration, reproducible representative then accessible pinned license-only comparison: coverage, accuracy against reviewed references, errors, runtime and stable repeat; no unexplained regression. | `LICENSE-3A`; safe `LICENSE-1B/2C` | **Pending.** Four-row/202-reference static comparisons are bounded checkpoints, not this collection gate or a legal accuracy estimate. |
| `HDL-0` | Written schema/consumer/conversion/routing/tool baseline with pinned representative commands and explicit native-tool/wrapper limitations. | M0 | **Accepted.** `docs/neutral_input_checkpoint.md`, `docs/hdl_discovery_checkpoint.md`, `830c715`; pinned Cocotb 2.1.0, Verilator 5.054, GHDL 6.0.0; NVC unavailable. |
| `HDL-1A` | Preserve authored versus ordered simulation source roles and metadata across direct/generated, missing/duplicate and legacy cases. | `HDL-0`; neutral v1.1 effective job | **Accepted.** Existing neutral input, HDL discovery and normal-workflow fixtures cover dictionary entries, selected order/library metadata, absent/empty and duplicate authored paths, direct/generated roles, and missing prepared RTL retaining authored evidence. Focused integrated run passed 26/26; see `docs/hdl_discovery_checkpoint.md`. No source or pinned report changed. |
| `HDL-1B` | Build routing follows actual selected compile inputs, not main original HDL; targeted Verilog, SystemVerilog, generated, VHDL and unresolved routes retain working behavior. | `HDL-1A` | **Open.** Neutral routing and legacy generated RTL correction `e059c9a` are accepted increments; the original complete route comparison is not separately accepted. Legacy CLI default remains flat pending paired caller migration. |
| `HDL-2A` | Top declaration recognition handles language/case, comments, strings, multiline declarations, duplicates and missing tops without replacing processor top with dependency/wrapper. | `HDL-1A` | **Accepted.** Existing direct top tests plus two focused multiline/instantiation and VHDL wrapper decoy fixtures in `8c184dd` cover the original §6 set; `tests/test_hdl_discovery.py` passed 18/18. The parser is unchanged. Pinned Ibex static HDL matched its reviewed reference; no new CSV report or simulation was needed. |
| `HDL-2B` | Bounded authored Chisel/SpinalHDL, Bluespec and supported Python recognition with negatives, ambiguity and generated-top independence. | `HDL-1A`, `HDL-2A` | **Accepted.** `830c715` focused framework fixtures and four pinned static reports: 8 CSV matches, 0 discrepancies, 12 unavailable dynamic and 28 unreviewed fields. |
| `HDL-2C` | LOC-free source-role classification, separate original/simulation HDLs and deterministic direct/generated/ambiguous/missing results unaffected by dependency size/order. | `HDL-2A/2B` | **Accepted.** `417704b`, legacy route correction `e059c9a`; 26 focused tests, one simulator smoke deselected. Five pinned static reports: 10 matches, 0 discrepancies, 15 unavailable, 35 unreviewed fields. |
| `HDL-3A` | Native VHDL routing preserves actual ordered sources, libraries, standard, generics and flags; installed GHDL/NVC synthetic wrapper fixture exercises elaboration, clock/reset and memory; missing wrapper fails explicitly. | `HDL-1B` | **Accepted for installed GHDL.** Ordered multi-library analysis and two-fetch clock/reset/memory fixture `c97623a`, `ab8f4b9`, `8a94b21` passed under GHDL 6.0/Cocotb 2.1.0, including a missing-wrapper negative. Direct-forwarding generic routing `7c9f94a`/`2e1ce27` passed 2/2 focused tests after correction: captured `-gWIDTH=9` and caller `--wave` both reached the run argv, and Cocotb observed 9 instead of the default 4; existing neutral Makefile tests passed 8/8. Incompatible wrappers fail closed. NVC is unavailable, so no NVC result is claimed. Pinned real-core `riscv-hls`/ORCA partial observations remain `HDL-3C` evidence. |
| `HDL-3B` | Remove conversion after applicable native gate; static audit and targeted tests show explicit native failure and unaffected Verilog routes. | `HDL-3A` | **Accepted.** `078908e` removed legacy GHDL synth-to-Verilog call sites, generated Verilog references and conversion-only repair helpers; `638dacc` preserved caller run options and preflight order. Missing native wrapper and unsupported simulator cases retain static labels and fail before compilation; direct and generated Verilog Makefile routes remain. Post-review focused tests passed 9/9 with two subtests, and one bounded native GHDL smoke passed. NVC remains unexecuted. |
| `HDL-3C` | Pinned compatible VHDL processor executes bounded workload with observable expected result and supported characterization; distinguish partial outcomes and installed simulator coverage. | `HDL-3A`; compatible Wrapper bridge; `M2-OBS` where needed | **Open.** Pinned `riscv-hls` and ORCA compile/elaborate, but no completed instruction/result; Wrapper dependency and custom HLS memory disposition are recorded. NVC unavailable. |
| `HDL-4A` | Serialize conventional/generated/ambiguous/missing HDL results, preserve static labels on failure and test legacy consumer projection/repeatability. | `HDL-2C`, `HDL-3A/3C` | **Open.** Neutral static-on-failure and pinned source classification exist; full output/consumer acceptance is not recorded. |
| `HDL-4B` | One final pinned HDL evaluation with reviewed denominators, changed/unresolved classes and representative native plus Verilog routes; no conversion fallback or unexplained regression. | `HDL-4A`, `HDL-3B/3C` | **Pending.** Existing four/five-row static comparisons are checkpoint evidence, not a collection or native integration pass. |
| `M2-OBS` | Master §4/§6 shared indexed live/wave observations carry timestamp, sampling phase, known mask, source identity and visibility; measure FST/GHW parity, choose format/fallback from evidence. | M0 event convention; simulator capture; Wrapper signals | **Open.** GHW capture `327ef21` and unit audit `5da144e` show external resolution metadata is required; FST capture `aacf7d0` matches two synthetic ReadOnly checkpoints but needed scratch `--trace-fst` injection. GHW identity/phase audit `5765eba` maps one array/record fixture, preserves unknown `U` values, and shows that installed `ghwdump` output omits a Cocotb-visible delta transient. Shared source/alias mapping, phase semantics, selected reader and fallback remain unverified. |

## Boundaries and validation

- The no-flag CLI remains legacy until callers explicitly migrate; neutral
  `core-config/v1` schema 1.1.0 is the target. Source order, per-file VHDL
  libraries, generics, flags and actual frontend argv must survive every
  routing change. Wrapper owns bridge compatibility; Inspector records missing
  wrappers and does not patch prepared cores or silently convert VHDL.
- `LICENSE-1B` and `LICENSE-2C` stay open on the demonstrated semantic false
  positives. The coordinator's decision retains current pinned selections
  without claiming general safety; an independent versioned corpus is a
  possible later solution, not a new mandatory gate. GHW/FST reader and
  phase uncertainty stays within `M2-OBS`, not an added parser phase.
- Apply risk-based focused tests to changed behavior, reuse unchanged credible
  evidence, and run the 202-row evaluator only for affected pinned reports.
  Report matches, discrepancies, unavailable and unreviewed separately;
  static matches never prove simulation or waveform behavior. Broad License
  and HDL comparisons remain the original `LICENSE-3B` and `HDL-4B` gates.
