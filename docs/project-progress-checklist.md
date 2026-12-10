# Inspector project progress

Status on 2026-12-10. Checkmarks identify accepted bounded checks, not whole-module acceptance. The [master plan](/home/gabcro/Code/Processor_CI/processor_ci_inspector_refactoring_plans/inspector_master_refactoring_plan.md) and detailed module plans define the remaining gates.

## Shared foundation

- [x] M0 neutral-input baseline, 202-row read-only evaluator, Cocotb upgrade, and normal neutral CLI route accepted through `830c715` on the foundation branch. The no-flag CLI default is still legacy until callers migrate explicitly.
- [ ] M1 neutral input and static labels as a whole. License 2C–3 and any remaining static integration gates remain open.
- [ ] M2 native simulation and shared observation as a whole. HDL 3A processor communication, NVC, native characterization and waveform/live equivalence remain open.
- [ ] M3 GPR storage, M4 write interface, M5 Datapath, M6 Forwarding, M7 ISA/timing and M8 cross-module integration.

## Accepted bounded checks

- [x] HDL 2B original framework recognition: `830c715`; four pinned static reports yielded 8 reviewed HDL/License matches, 0 discrepancies, 12 unavailable dynamic fields and 28 unreviewed fields among the 202 reference rows. No simulation pass was claimed.
- [x] LICENSE 2A configured source headers: foundation `df59c9b`, integrated as `a6dd1b5`; four pinned static reports yielded 8 matches, 0 discrepancies, 12 unavailable and 28 unreviewed fields. The reports stopped before simulation.
- [x] HDL 3A ordered GHDL build prerequisite: `c97623a`, `ab8f4b9`, documented in `a2bbc21`. A real GHDL 6.0/Cocotb 2.1.0 fixture preserved interleaved per-file libraries, source order and flags; focused Makefile tests passed 8/8. NVC was unavailable.
- [x] HDL 3A native clock/reset and instruction fetch fixture: `8a94b21`; GHDL 6.0.0/Cocotb 2.1.0 executed two request/response cycles through a VHDL wrapper with observed reset, PC, address and returned words. Bounded tests passed 4/4. A real pinned processor, NVC and waveform gates remain open.
- [x] HDL 3A pinned `riscv-hls` compile/elaboration preflight: `b906350`, disposition corrected in `35fe671`. Three configured VHDL sources and the native wrapper compiled/elaborated under GHDL 6.0.0; a read request at address zero was observed. The wrapper does not consume its ACK mux and both Cocotb probes failed before proving a completed transaction, so real-core simulation acceptance remains open.
- [x] HDL 3A pinned `riscv-hls` CE observation: `8b92ba9`; GHDL 6.0.0/Cocotb 2.1.0 ran the real wrapper with ACK held low and observed an active synchronous memory read CE at address zero followed by CE deassertion. One bounded probe passed. Instruction execution, completed transaction and Wishbone qualification remain unproven; the real-core gate stays open.
- [x] HDL 3A pinned ORCA compile/elaboration preflight: `8719065`, diagnostic opt-in gate `4c342b2`. GHDL 6.0.0 compiled 23 ordered sources and elaborated the native wrapper; Cocotb observed reset idle but no known active instruction request in 80 clocks. The opt-in probe currently fails and is skipped in default pytest. Request/transaction and real-core qualification remain open.
- [x] M2 bounded GHW capture audit: `327ef21`; one synthetic GHDL 6.0.0/Cocotb 2.1.0 run produced a 1,260-byte GHW trace with visible top, internal, array and record values matching five live ReadOnly checkpoints. `ghwdump` labels picosecond-aligned counts as fs; timestamp unit, aliases, phase equivalence and format choice remain open.
- [x] M2 GHW time-unit audit: `5da144e`; two bounded ps/fs GHDL captures and raw GHW bytes show tick counts scale by 1000 with configured resolution, while GHW 6.0 header has no unit and `ghwdump` hard-codes `fs`. Timed consumers require trusted external resolution metadata; reader implementation and phase equivalence remain open.
- [x] LICENSE 2A bounded README licensing evidence: `4b95768`; 44 focused license tests passed after integration. This did not change the four previously pinned main-license selections.
- [x] LICENSE 2A unconfigured repository header inventory: `68b9119`, traversal bound `4ce4802`; unconfigured source expressions enter `other_licenses` only, with deterministic 512-candidate, 4096-entry and per-file limits plus incomplete-scan diagnostics. The full focused License set passed 52 tests after integration. LICENSE 2A evidence collection is accepted; configuration applicability and main/other conflict policy remain License 2B/2C.
- [x] LICENSE 2B configuration-aware evidence scope: `382797c`; two synthetic monorepo configurations resolve their own ancestor documents, while vendor-heavy divergent dependencies widen scope to repository without voting. Missing/generated paths retain partial evidence. Focused License tests passed 55; four pinned reports changed only new scope diagnostics, so the CSV `main_license` field was unaffected. License 2C classification remains open.
- [x] HDL 2C LOC retirement and source-role classification: `417704b`, with generated flat-config legacy simulator routing corrected in `e059c9a`. Focused tests passed 26, with one real simulator smoke deselected. Five pinned static reports yielded 10 matches, 0 discrepancies, 15 unavailable reviewed fields and 35 unreviewed fields among 202 rows. The CSV result is not simulation or waveform evidence.
- [x] ISA 0A read-only basic test-corpus audit: `65089f6`; 166 legacy source/memory/reference triples yielded only 68 nonempty memory/reference pairs, alongside 599 tracked package sources. RV32I, RV32M and RV64 samples were inspected. The Tests checkout had 31 unrelated dirty entries, while counted basic assets were clean at pinned HEAD `adb5029`; no test execution or ISA support was inferred.
- [x] ISA 0B five-artifact readiness audit: `ca70883`; pinned ignored JSON/ELF hashes expose linked target PCs and memory symbols, while target-instance identity, reset, completion and timing contracts are unresolved. This read-only prerequisite is not ISA 0B acceptance.
- [x] ISA 0B focused fixture specification: `f5f0592`; seven rows stage the existing GPR, memory, compressed/relocated, non-observable timing and invalid/stale metadata cases against the coordinator's ownership decision. Inputs, implementation and execution remain pending; ISA 0B stays open.

## Active and next evidence

- [ ] HDL 3A pinned real VHDL processor and NVC gates. The accepted synthetic fixture establishes native simulation but not real-core characterization.
- [ ] ISA 0B target metadata and ISA 0C extension catalog remain open. Dynamic ISA evidence waits for GPR and shared observation prerequisites.
