# M2-OBS real-wrapper binding admission boundary

Date: 2026-12-12. This is a source-only review of the two direct-RTL
representatives in [HDL-4B](../hdl/hdl4b_pinned_evaluation.md). It does not create a
`Binding`. Master [§4](</home/gabcro/Code/Processor_CI/processor_ci_inspector_refactoring_plans/inspector_master_refactoring_plan.md>) requires indexed live/waveform observations with timestamp, sampling phase, known mask, source identity and visibility, and requires same-checkpoint parity and a measured format/fallback decision. The frozen [`M2-OBS` row](../../active-m1-m2-freeze-ledger.md) remains **Open** with its fixed 21 IDs. The accepted GNU body-only null policy is unaffected.

## Read-only pins and command results

The roots checked were `/home/gabcro/Code/Processor_CI/RV-Bench/config/cores`,
`/home/gabcro/Code/Processor_CI/RV-Bench/cores`, and
`/home/gabcro/Code/Processor_CI/wrappers`. `sha256sum` on the two config JSONs,
two selected cores and two wrappers returned exactly:

| Key | Config JSON SHA-256 | Authored checkout `git rev-parse HEAD` | Selected core SHA-256 | Wrapper SHA-256 |
| --- | --- | --- | --- | --- |
| `ibex` | `4bd90ca5fcb2b824fa41ce89616d113f8dcf261daa4e0c873edca06c55b12216` | `19592a1fc7ba7e85427906cd4d86b8356b91a45d` | `rtl/ibex_top.sv` `4ac2430fa4467bf9be66afc90465240c216f36d0158ec6d0f7064bb36d9a200e` | `ibex.sv` `ea5b567ae37fd6c74164b33161fdfcfe47992c5de89c4e2d610151b23ae7e88b` |
| `picorv32` | `5d1ebde8a445dccafb619c42a8c10780b9bbcf96d79c13728da13091216d50d1` | `87c89acc18994c8cf9a2311e871818e87d304568` | `picorv32.v` `0836050971b3c6cdd28ac3b1e5719a67fb645161912bef1e472e63995ceb0622` | `picorv32.sv` `a65ce8b18ab0bfc84589ae9e6f52f7678566c2d45f6c423ca89ef5dc3f8d8bae` |

Read-only commands were `sha256sum` on those six files, `git -C <core checkout> rev-parse HEAD` for each checkout, `nl -ba` on the two configs/core files/wrappers, and bounded `rg -n` for `processorci_top`, `Processor`, the selected address ports, `core_addr`, assignments and macro guards. All six digests and both HEADs match the task pins. The wrapper search found one `module processorci_top`, one selected `Processor` instance and one selected address association per wrapper. Across each whole wrapper, the `core_addr` search found the simulation output declaration, the nonsimulation local declaration, the nonsimulation Controller input association and the selected core association; it found no `core_addr` assignment. No import, elaboration, generated source, simulation, trace conversion or collection was run.

## Source-side association proved at these pins

| Key | Config and authored declaration | Wrapper source path in the `SIMULATION` branch | Source-side conclusion |
| --- | --- | --- | --- |
| `ibex` | `config/cores/ibex.json:2-3,7,66,68-76` selects folder `ibex`, top `ibex_top` and `rtl/ibex_top.sv` in both `files` and `sim_files`; `:89-90` selects `-DPIPELINED_WISHBONE`. `cores/ibex/rtl/ibex_top.sv:15,73-78` declares `module ibex_top` and 32-bit output `instr_addr_o`. | `wrappers/ibex.sv:12,31-38` has the sole `processorci_top` declaration and a 32-bit output `core_addr` under `SIMULATION`; `:70-80` has a separate nonsimulation local declaration. `:197-207` has `ibex_top Processor` and exactly `.instr_addr_o(core_addr)`. | The selected 32-bit Ibex instruction-address **output port** is directly associated with the 32-bit simulation wrapper output, with no intervening address assignment or index in these bytes. The `PIPELINED_WISHBONE` guarded logic at `:159-172` changes ACK/read-data handling, not this address association. `ENABLE_SECOND_MEMORY` is defined at `:9` and guards separate data-memory ports at `:51-61`; it does not guard the instruction address. |
| `picorv32` | `config/cores/picorv32.json:2-7` selects folder `picorv32`, top `picorv32` and sole file `picorv32.v`; there is no `sim_files` override. `cores/picorv32/picorv32.v:62,89-99` declares `module picorv32` and 32-bit output `reg mem_addr`. | `wrappers/picorv32.sv:10,29-36` has the sole `processorci_top` declaration and a 32-bit output `core_addr` under `SIMULATION`; `:60-69` has a separate nonsimulation local declaration. `:187-195` has `picorv32 Processor` and exactly `.mem_addr(core_addr)`. | The selected 32-bit PicoRV32 memory-address **output port** is directly associated with the 32-bit simulation wrapper output, with no intervening address assignment or index in these bytes. The `PIPELINED_WISHBONE` guard at `:149-162` changes ACK/read-data handling; `ENABLE_SECOND_MEMORY` guards separate ports at `:41-51`, not the address association. |

These are two distinct source ports, `instr_addr_o` and `mem_addr`, feeding
the same wrapper port name in different wrappers. Their names and widths do
not establish a common internal signal, a live handle or a waveform alias.
The core instances themselves lie outside the `SIMULATION` conditional, but
the reviewed path is specifically the simulation output branch. Effective
compile defines and selected source order must still be pinned to any run;
the config alone does not prove the eventual compile argv. The accepted
[neutral Ibex checkpoint](../input/neutral_input_checkpoint.md) and HDL-4B normal
route establish successful simulation at their pins, not this internal
observation binding. They give no corresponding PicoRV32 live/trace capture.

## Finite adversarial admission matrix

| Challenge | Boundary result |
| --- | --- |
| Stale config, selected core, wrapper digest, or authored checkout HEAD | Fail source admission for that key; stop rather than use a nearby source. |
| Wrong config top or folder, or selected file absent from effective source role | Fail source admission; a matching module name elsewhere does not repair selection. |
| Missing or duplicate selected `Processor` instance | Fail source admission; hierarchy would be nonunique or absent. |
| Swapped `.instr_addr_o`/`.mem_addr` association, or another address association to `core_addr` | Fail source admission for the claimed mapping. |
| `SIMULATION` branch or other effective macro condition differs from the reviewed branch | Fail this source admission until exact effective defines and branch are re-reviewed against pinned bytes. |
| Same-named but unrelated source, live or trace signal | Source spelling alone is insufficient; require independently attributed live path and trace declaration/ID. A conflicting identity fails binding admission. |
| Ambiguous array element, packed range, index, or width | Fail source admission if the declaration or association cannot uniquely identify its source element/width. If source is unambiguous but backend indexing or range differs, require runtime live/trace evidence; reject conflicting or duplicate IDs. |

This table is a finite review of these bytes, not a general HDL resolver or
an assertion about elaborated alias rules.

## Evidence required before `source_verified=True`

The successful [parity-fixture provenance checkpoint](m2_binding_provenance_checkpoint.md)
pins exact core/wrapper bytes and `u_core` associations, an attributed Cocotb
live excerpt at 5,000 and 15,000 ps, and the selected FST/GHW trace digest,
declaration path, ID and array range. Its 21 focused tests include changed
source, instance, index, path, width and ID controls. It admits only those
fixture mappings; equal values and shared IDs do not prove aliases.

For either real key, the current review supplies only pinned config, authored
core and wrapper source facts. One real binding still needs these independent
pins: (1) effective selected source role/order, wrapper bytes, compile argv
and defines for the run; (2) elaborated `processorci_top.Processor` instance
path and the specific source port's 32-bit `[31:0]` range with no array index;
(3) an actual visible Cocotb handle at its exact live path, width/range and
sampling timestamp/phase; (4) a same-run trace digest with unique declaration
path, ID, width/range and event at the physical time, plus capture resolution
and phase interpretation. The wrapper `core_addr` top port and the internal
`Processor` output may be flattened, renamed or represented as aliases by
Verilator; identical bits do not prove they are the same trace identity.
Backend-specific alias and hierarchy behavior would need separate proof for
GHDL or NVC. A timestamp-only settled FST/GHW event cannot by itself claim
Cocotb `ReadOnly` or delta-phase equivalence. No current saved real-core
live/trace evidence supplies these pins for either case, so
`source_verified=True` remains unavailable for both. No `Binding` or default
waveform format is selected.

## Bounded next decision

The smallest follow-up is **one 32-bit Ibex instruction-address output**,
`processorci_top.Processor.instr_addr_o`, on the already proven Ibex
Verilator/Cocotb route, with its wrapper association to
`processorci_top.core_addr`. Pin the exact config/core HEAD/core and wrapper
digests above, effective `sim_files` and compile argv/defines, elaborated
instance path, one explicitly timed post-`ReadOnly` Cocotb handle with width
and visibility, and one same-run FST digest plus decoded declaration
path/ID/range, resolution and physical timestamp. Include negative controls
for changed source/association, absent or duplicate instance, wrong live
path/width, wrong or duplicate trace ID/range, and phase/time mismatch.
An actual live-plus-trace capture requires the **exclusive simulator slot**;
the present source review does not. Even a completed Ibex binding would not
establish general wrapper support or choose a default format.
