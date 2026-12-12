# M2-OBS source-only binding admission checkpoint

`src/observation_binding_admission.py` adds immutable source-selection, live-path, trace-declaration, pin, and reviewed-identity records. `admit_binding` issues the existing `Binding(source_verified=True)` only for one exact requested element whose records agree with independently supplied SHA-256 pins and an explicit source/declaration review statement. Failure returns a typed reason and no binding. The function reads no files, parses no HDL, captures no handle, and decodes no trace. The caller remains responsible for verifying artifact bytes and the truth of its review statement.

## Committed evidence and pins

| File | SHA-256 of complete file | Use |
| --- | --- | --- |
| `tests/test_m2_cross_format_parity.py` | `9310e7612d26d79156e505d8d8766188e5a219e27e97f53a1084899dcb3e9d31` | Committed SV core and wrapper literals |
| `tests/fixtures/m2_binding_live_excerpt.json` | `517817a7f5b1390f0b49838309bb50a00139e4ca419b33e6fcb65e77dbb24998` | Attributed Verilator live records and run pins |
| `tests/fixtures/m2_parity_verilator.fst` | `150f3c945a6b3bcaeecdba1bd842ec31956128e2f683cd07f9ce30981977e308` | Captured trace artifact pin |
| `docs/m2_binding_provenance_checkpoint.md` | `00bb1f2d94c75a874ac4565d9004de1cd0c33bda66332202be3b28b8e73bef51` | Reviewed FST declaration path and selected ID |
| `tests/fixtures/m2_ibex_binding_excerpt.json` | `8838f2e1aa80b312248856f78ff598fd9c77b433e1f2995eabddbafe707eb501` | Real-core unresolved control |
| `docs/m2_ibex_live_fst_binding_checkpoint.md` | `c5d50e3c2f3e357c7869c711c8bd39d7358da89e263994d4040a48e1928522e0` | Real-core attribution limits |

The accepted SV core literal hashes to `c5ae5537ca8eebc339b1058ccc6719a87efe3c02a5c64b3d386e3b2fbd510baf`; the wrapper literal hashes to `942c262e5d7090213f904edc7d6336669886969f3c1b62fb8cd7490a76cdc827`. The run report pin is `1da5fda05b2fac7d5ba8a82d7ec6dafcb531a3af84a18f80effcb3901d113fbf`. The test checks the literal declarations and instance association, excerpt attribution and live fields at both recorded times, and trace file digest. The reviewed declaration from the checkpoint selects `u_core.words[0]`: live `processorci_top.u_core.words[0]`, FST `processorci_top.u_core.words.words[0]`, ID `.`. The extra FST `words` is specific to this fixture. It is not an alias rule.

The Ibex excerpt pins config `4bd90ca5fcb2b824fa41ce89616d113f8dcf261daa4e0c873edca06c55b12216`, core top `4ac2430fa4467bf9be66afc90465240c216f36d0158ec6d0f7064bb36d9a200e`, wrapper `ea5b567ae37fd6c74164b33161fdfcfe47992c5de89c4e2d610151b23ae7e88b`, run live artifact `b6584e08f74ea4983da11c2ab27e623d6a2058eb8fda76c69fa10b96cd14e4f4`, and FST `a39e8157de8c8535e6992b9304f0c5ef6d5d1f593cdc7745a6495788fdccb5b2`. It records `processorci_top.Processor.instr_addr_o`, width 32, `[31:0]`, ID `J#`. The source/config/wrapper and capture pins remain the control; changing any leaves the case unresolved. Its committed JSON has hashes and the selected declaration, but no independent `reviewed_source_identity` or `reviewed_declaration_identity` proof field, and the external source and wrapper bytes are not committed here. This slice therefore supplies no Ibex review statement and admits no Ibex binding. Handcrafted metadata cannot substitute for that missing proof.

## Focused result and limits

`python -m pytest -q tests/test_m2_binding_admission.py` — **19 passed in 0.11 s**. The accepted case is the pinned parity element. Rejected cases include changed source, wrapper, run, and trace pins; wrong instance or port; swapped index; wrong width, path, ID, or format; duplicate selected ID or evidence; absent reviewed identity; and a same-value decoy represented by another logical identity. No values enter the admission function.

The live phase label remains `ReadOnly`; the waveform declaration label remains `settled-at-timestamp`. Admission proves neither physical alias identity nor waveform phase equivalence. General source parsing and generated wrapper mapping, backend aliases, consumer wiring, cross-format parity, and automatic format selection remain open. `M2-OBS` remains **Open**.
