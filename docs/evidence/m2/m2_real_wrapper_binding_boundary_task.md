# M2-OBS real-wrapper binding admission boundary

**Status:** prepared from accepted Inspector `0551163`. This is one
source-only provenance review, not a binding resolver, new capture route,
consumer integration, or gate closure. Keep `M2-OBS` Open, the fixed 21 IDs,
and the accepted GNU body-only null policy.

## Concrete question

The shared observation contract accepts a caller-supplied
`Binding(source_verified=True)`. Parity-fixture tests justify that flag only
for their exact source, wrapper, live handle and trace declaration pins.
For two real configurations already reviewed in HDL-4B, determine which
**source-side** facts can be proved from the selected config, authored core
and actual `processorci_top` wrapper, and exactly which live/trace facts are
still missing before the same flag can be admitted. Compare the two
distinct core port names that feed the wrapper's `core_addr` signal;
do not infer identity from equal values or matching names alone.

## Exact read-only inputs

Use the accepted HDL-4B representative review
`docs/hdl4b_pinned_evaluation.md` and pin the following current files
before interpreting them. The authored core checkout HEADs are part of
the evidence; a changed file, HEAD or config stops that case.

| Key | Config SHA-256 | Checkout HEAD | Selected core file SHA-256 | Wrapper SHA-256 |
| --- | --- | --- | --- | --- |
| `ibex` | `4bd90ca5fcb2b824fa41ce89616d113f8dcf261daa4e0c873edca06c55b12216` | `19592a1fc7ba7e85427906cd4d86b8356b91a45d` | `rtl/ibex_top.sv`: `4ac2430fa4467bf9be66afc90465240c216f36d0158ec6d0f7064bb36d9a200e` | `wrappers/ibex.sv`: `ea5b567ae37fd6c74164b33161fdfcfe47992c5de89c4e2d610151b23ae7e88b` |
| `picorv32` | `5d1ebde8a445dccafb619c42a8c10780b9bbcf96d79c13728da13091216d50d1` | `87c89acc18994c8cf9a2311e871818e87d304568` | `picorv32.v`: `0836050971b3c6cdd28ac3b1e5719a67fb645161912bef1e472e63995ceb0622` | `wrappers/picorv32.sv`: `a65ce8b18ab0bfc84589ae9e6f52f7678566c2d45f6c423ca89ef5dc3f8d8bae` |

Roots: `/home/gabcro/Code/Processor_CI/RV-Bench/config/cores`,
`/home/gabcro/Code/Processor_CI/RV-Bench/cores`, and
`/home/gabcro/Code/Processor_CI/wrappers`. Inspect source as text;
do not import, elaborate, generate or run it. The accepted neutral Ibex
simulation in `docs/neutral_input_checkpoint.md` proves a normal route,
not an internal observation binding. Do not reopen F03x behavior.

## Ownership and finite acceptance

- Own only new `docs/m2_real_wrapper_binding_boundary.md`. No production,
  test, fixture, ledger/checklist, config, wrapper or upstream checkout
  edits. Do not launch a simulator or convert a trace. Report exact SHA,
  Git HEAD and read-only command results in the new document.
- For each key, verify the config's selected top and file entry, the core
  module declaration and the wrapper's unique `processorci_top` plus
  `Processor` instance. In the `SIMULATION` branch, trace exactly one
  address output association to `core_addr`: Ibex
  `.instr_addr_o(core_addr)` and PicoRV32 `.mem_addr(core_addr)`. Confirm
  declared widths and any intervening assignment or macro condition from
  source bytes. Record the actual line/path evidence, without presenting
  a source expression as a waveform or live-handle identity.
- Use a finite adversarial matrix: stale config/core/wrapper digest,
  wrong config top or folder, missing/duplicate core instance, swapped
  address association, macro branch mismatch, same-named but unrelated
  signal, and an ambiguous array or width. State whether each case fails
  source admission or requires runtime evidence. This is a review table;
  no general HDL parser or regex-based production resolver is authorized.
- Compare the successful parity-fixture binding provenance contract with
  these real cases and list the minimum independent evidence still needed:
  selected effective source role and wrapper bytes, hierarchical instance
  path, source signal width/index, actual Cocotb live path/visibility,
  trace declaration path/ID/range and physical time/phase. Name any
  backend-specific alias or flattening uncertainty. If no current saved
  real-core live/trace evidence proves these, leave `source_verified`
  unavailable for both cases; do not manufacture a `Binding` or set a
  default format.
- End with one bounded next implementation/evidence decision: the exact
  smallest real-core signal and backend that could complete one binding,
  its required pins and negative controls, and whether it needs the
  exclusive simulator slot. Do not claim general wrapper support from
  these two examples. Cite the original master §4 observation requirement
  and the current frozen `M2-OBS` row.

## Resource budget

**Source-only; no simulator slot.** Two pinned real configurations,
their four selected source/wrapper files, the two config JSON files,
accepted Inspector checkpoints and no collection run. Use bounded text
searches and hash/Git checks only. A changed pin or missing source yields
an explicit unresolved case and does not expand the sample.
