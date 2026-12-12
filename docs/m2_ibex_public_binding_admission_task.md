# Frozen M2-OBS real Ibex public binding admission

**Base:** clean Inspector commit `8ae0ac0`. **Disposition before work:** M2-OBS Open, fixed 21 gate IDs, 17 unresolved License mains. This is source-only work; no simulator slot is reserved.

## Exact question

Can the new pinned real-SV `SourceSelection` for Ibex be combined with the independently saved real Ibex Cocotb `ReadOnly` and FST declaration records through public `admit_binding`? The prior Ibex capture established a fixture-specific source/live/settled identity, but the public admission API was added later and has not accepted this Ibex case. The source extractor alone issues no `Binding`.

## Worker ownership and budget

Own only new `tests/test_m2_ibex_public_binding_admission.py` and new `docs/m2_ibex_public_binding_admission_checkpoint.md`. No production edit, no fixture edit, no ledger/checklist edit. No HDL compile/run, no Verilator preprocessing, no `fst2vcd` conversion. Read the existing exact preprocessed record in `tests/test_m2_real_sv_source_association.py`; do not manufacture new provenance. Run the new focused pure test and directly implicated admission/source tests once after implementation, plus syntax and diff checks. Record exact commands/results. Use `/tmp/orca-fixed orchestration ...` for status and `worker_done` because bundled `orca` fails startup on this host. Commit the two owned files and report the commit SHA.

## Pinned inputs and acceptance

- `src/observation_sv_source_binding.py` and its accepted Ibex profile, including core SHA `4ac2430fa4467bf9be66afc90465240c216f36d0158ec6d0f7064bb36d9a200e`, wrapper SHA `ea5b567ae37fd6c74164b33161fdfcfe47992c5de89c4e2d610151b23ae7e88b`, config SHA `4bd90ca5fcb2b824fa41ce89616d113f8dcf261daa4e0c873edca06c55b12216` and exact recorded `-E` bytes.
- `tests/fixtures/m2_ibex_binding_excerpt.json` and saved raw files under `/tmp/m2-ibex-live-fst-49977827/`. Rehash the excerpt and actual `live.jsonl`, `dump.fst`, `dump.vcd`, and passing `cocotb.xml` against excerpt pins; classify a missing raw file as unsupported, not a pass.
- Independently parse the complete saved VCD declarations to verify one 32-bit `[31:0]` `processorci_top.Processor.instr_addr_o` with globally unique selected ID `J#`; check its settled event remains the known 0x80 value through 5,000 and 15,000 ps. Attribute two exact `ReadOnly` live rows to `live.jsonl` and the excerpt. Check the wrapper `.instr_addr_o(core_addr)` source association through the extractor; do not use a signature result as identity proof.
- Construct `Pins`, the extracted `SourceSelection`, `LivePath`, `TraceDeclaration` and explicit `ReviewedIdentity` only after raw checks. Public `admit_binding` must return one `source_verified` fixture-specific 32-bit `Binding`, with exact source/live/waveform paths and `J#`. The source extractor output alone must remain unresolved by admission.
- Adversarial controls must reject changed core/wrapper/config/preprocessed pins, live path/width/index/phase/time attribution, trace path/ID/range/event identity, duplicate selected ID, missing or false independent review, and mismatched capture pins. Each control should fail closed before an admitted binding.

The address is constant across both checkpoints. Matching settled FST values and live `ReadOnly` values do **not** establish waveform `ReadOnly`/delta equivalence, physical alias identity, general wrapper binding, consumer behavior, ISA correctness, or a production trace format/default. Preserve M2-OBS Open and the previous failed/limited evidence.
