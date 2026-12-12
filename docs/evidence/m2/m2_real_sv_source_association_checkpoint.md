# M2-OBS real SV source-association checkpoint

**Outcome:** the two frozen simulation wrappers each yield one `SourceSelection` for the instruction-address output. This is a bounded source-wiring result. `M2-OBS` remains **Open** for general source mapping, waveform phase and alias semantics, broader consumers, and format selection.

## Source and preprocessing pins

All caller-supplied raw bytes matched the task's SHA-256 pins. Core checkout HEADs matched `19592a1fc7ba7e85427906cd4d86b8356b91a45d` (Ibex) and `87c89acc18994c8cf9a2311e871818e87d304568` (PicoRV32). The published configs select `ibex_top` with `rtl/ibex_top.sv`, and `picorv32` with `picorv32.v`. The selected core declarations are respectively `output logic [31:0] instr_addr_o` and `output reg [31:0] mem_addr`. The two raw wrappers have the pinned hashes in the task. `/usr/bin/verilator` matched SHA-256 `d74a5f9cbe9665135fcdcfe2415894e26951d98eb5f01621c38955e6845003d9`.

Only these two source-only commands ran, each with return code zero and empty stderr:

| Wrapper | Exact argv | Preprocessed bytes | Preprocessed SHA-256 |
| --- | --- | ---: | --- |
| Ibex | `/usr/bin/verilator -E -DSIMULATION -DPIPELINED_WISHBONE /home/gabcro/Code/Processor_CI/wrappers/ibex.sv` | 6,974 | `062cd253999bb02c22846f24aa11b0777b1758693334e5a9ebc4968dca31e1e4` |
| PicoRV32 | `/usr/bin/verilator -E -DSIMULATION /home/gabcro/Code/Processor_CI/wrappers/picorv32.sv` | 4,532 | `5e98f45963cd4950098b88990485d4470a076a417d5133f09380ec0135df7828` |

Both outputs contain only `line` markers naming their pinned raw wrapper path. The fixed output hashes and sizes, exact argv, tool hash, raw wrapper hash, and empty stderr bind the selected text to those measured passes. An altered stream with a recomputed hash is unsupported by this frozen profile. The compressed exact outputs are embedded in the new pure test file, so tests do not invoke the preprocessor.

## Selected associations

| Case | Unique wrapper output | Unique instance | Unique named association | `SourceSelection` logical path |
| --- | --- | --- | --- | --- |
| Ibex | `processorci_top` `output logic [31:0] core_addr` | `ibex_top Processor` | `.instr_addr_o(core_addr)` | `Processor.instr_addr_o` |
| PicoRV32 | `processorci_top` `output logic [31:0] core_addr` | `picorv32 Processor` | `.mem_addr(core_addr)` | `Processor.mem_addr` |

The selected text has no other `core_addr` reference, declaration, or assignment. The extractor returns a reason and no selection for a changed digest, mismatched preprocessing record, missing or duplicate top/instance/port, wrong target, width or direction change, extra driver/reference, unsupported syntax, or an unresolved preprocessor directive. The pure structural tests mutate selected text, including wrong and duplicate associations, slices, concatenation, expression targets, duplicate declarations, decoy comments, and a changed core top. They also change raw bytes and independently supplied digest pins. There is no fallback to matching values or a signature and no profile for another wrapper.

## Admission boundary and checks

The extractor returns `SourceSelection` only; it has no `source_verified` field or admission authority. The composition test passes each exact selection to `admit_binding`: with no live path or trace declaration the result is `missing_evidence`, and with those records but no independent review the result is `identity_unreviewed`. A test-supplied separate `LivePath`, `TraceDeclaration`, `Pins`, and affirmative `ReviewedIdentity` admits the record. That synthetic composition is an API control, not a new review or live proof for either run.

`python -m pytest -q tests/test_m2_real_sv_source_association.py tests/test_m2_binding_admission.py tests/test_m2_picorv32_admission_provider.py`: **43 passed**. No HDL compile, simulator, waveform conversion, or collection ran.
