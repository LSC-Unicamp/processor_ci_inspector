# M2-OBS PicoRV32 admission and provider checkpoint

**Disposition:** one exact, source-verified binding admitted for `processorci_top.Processor.mem_addr[31:0]` on the accepted two-fetch run. `M2-OBS` remains Open.

The focused [test](../../../tests/test_m2_picorv32_admission_provider.py) rehashed the actual selected core and wrapper, the committed excerpt and VCD, and immutable copies of the raw FST and live JSONL. It reviewed the core's single `output reg [31:0] mem_addr`, the wrapper's single `picorv32 Processor` instance and `.mem_addr(core_addr)` association, and the VCD's unique `D` declaration at `processorci_top.Processor.mem_addr [31:0]`. The raw live rows independently attribute all-known 32-bit values `0x00000000` at 34,002 ps and `0x00000004` at 52,005 ps to that path, instance and `ReadOnly` phase. The committed excerpt identifies both accepted fetches and the same-run settled waveform checkpoints.

| Input | Size | SHA-256 |
| --- | ---: | --- |
| Selected core `/home/gabcro/Code/Processor_CI/RV-Bench/cores/picorv32/picorv32.v` | 94,657 | `0836050971b3c6cdd28ac3b1e5719a67fb645161912bef1e472e63995ceb0622` |
| Selected wrapper `/home/gabcro/Code/Processor_CI/wrappers/picorv32.sv` | 5,404 | `a65ce8b18ab0bfc84589ae9e6f52f7678566c2d45f6c423ca89ef5dc3f8d8bae` |
| [Excerpt](../../../tests/fixtures/m2_picorv32_clocked_reset_excerpt.json) | 8,651 | `86d537d62b1b38b53d711b554d29c85947e1d222d97225e7cf77a8ea77767774` |
| [VCD](../../../tests/fixtures/m2_picorv32_clocked_reset.vcd) | 20,520 | `f5393f2708564d1a800b3a2454b95f57e71f8be3adf4d387b506f190dd03a6a0` |
| [FST](../../../tests/fixtures/m2_picorv32_clocked_reset.fst) | 4,185 | `3f2457504fd6777782cdfa0efe02828e5b8ae061ecc576c6a0d246f31d20fbe6` |
| [Live JSONL](../../../tests/fixtures/m2_picorv32_clocked_reset_live.jsonl) | 3,241 | `1eed9a0716b45043cfa90762a7e7bb79b03356001a8217f88f369d16f0cae9e1` |

The test creates `Pins`, `SourceSelection`, `LivePath`, `TraceDeclaration` and explicit `ReviewedIdentity` after those checks. Public `admit_binding` returns exactly one `source_verified=True` binding with waveform ID `D`. Stale source, wrapper, run, trace and excerpt pins; wrong instance, port, path, width or ID; duplicate declaration; missing review; and changed raw live attribution fail closed.

Passing that binding to public `observe` for 34,002 ps at `settled-at-timestamp` gives reader reason **`width_mismatch`** and no selected value. This is the first guard: the bounded FST reader requires an 8-bit request before its 4,096-byte source/FST and 16,384-byte converted VCD limits are reached. The selected core is 94,657 bytes, FST 4,185 bytes, and VCD 20,520 bytes. No `fst2vcd` conversion ran. The binding remains admitted even though this provider cannot read the capture. A settled waveform candidate is rejected for a `ReadOnly` request with `phase_mismatch`; a separately attributed live candidate with its original phase and matching source, path, time and width is selected. Mutations of those proofs remain unresolved.

Focused run: `17 passed in 0.06s`. Directly implicated admission, contract and no-conversion provider checks plus the focused test: `68 passed in 0.19s`. No simulator or converter ran. The earlier failed and constant Pico runs remain separate evidence. This checkpoint makes no physical alias, delta parity, generated-wrapper mapping, GPR/datapath consumer, general binding, or FST default claim.
