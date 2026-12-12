# M2-OBS PicoRV32 address alias boundary

**Disposition: source connection and two-time value agreement; physical and phase alias identity remain unresolved.** This source-only check reuses the accepted clocked-reset run without launching a simulator or converting a trace. `M2-OBS` remains Open; the 21 fixed ledger IDs and the 17 unresolved License mains are unchanged.

## Pinned input and observation

The retained [clocked-reset excerpt](../../../tests/fixtures/m2_picorv32_clocked_reset_excerpt.json) has SHA-256 `86d537d62b1b38b53d711b554d29c85947e1d222d97225e7cf77a8ea77767774`. Its [committed converted VCD](../../../tests/fixtures/m2_picorv32_clocked_reset.vcd) is 20,520 bytes, SHA-256 `f5393f2708564d1a800b3a2454b95f57e71f8be3adf4d387b506f190dd03a6a0`. The pinned wrapper `/home/gabcro/Code/Processor_CI/wrappers/picorv32.sv` has SHA-256 `a65ce8b18ab0bfc84589ae9e6f52f7678566c2d45f6c423ca89ef5dc3f8d8bae`. The preceding checkpoint verified its core source, config, tool, run and artifact pins and the accepted fetch handshakes.

The wrapper has exactly one `picorv32 Processor` instance and directly associates its `.mem_addr(core_addr)` port. The VCD declares three separate 32-bit `[31:0]` paths with distinct identifiers:

| Scope-qualified path | VCD ID | Events (ps, value) |
| --- | --- | --- |
| `$rootio.core_addr` | `'` | `(0, 0x00000000)`, `(46,005, 0x00000004)` |
| `processorci_top.core_addr` | `0` | `(0, 0x00000000)`, `(46,005, 0x00000004)` |
| `processorci_top.Processor.mem_addr` | `D` | `(0, 0x00000000)`, `(46,005, 0x00000004)` |

The retained Cocotb log/excerpt names the internal and top paths separately. At 34,002 and 52,005 ps, their `ReadOnly` samples have identical all-known 32-bit values `0x00000000` and `0x00000004`. The prior check independently selected the internal VCD ID `D` at those physical times and labeled it `settled-at-timestamp`.

The new [source-only control](../../../tests/test_m2_picorv32_alias_boundary.py) pins the excerpt, VCD and wrapper bytes, direct source association, all three declaration paths/widths/ranges/distinct IDs, complete co-event sequences, and both phase-labelled live rows. It rejects changed source association, ID, range, event time, top event bits, live top bits or phase, and waveform checkpoint time. Its focused test passed 1/1. No simulator or converter ran.

## Meaning and next evidence

The direct source association proves how this wrapper connects the core output. The three different VCD IDs do **not** prove a single physical or simulator object; equal settled events and two equal live samples do not establish equality at every delta cycle. The waveform lacks a Cocotb `ReadOnly` phase marker, so it cannot prove that its 46,005 ps event corresponds to the `ReadOnly` trigger rather than another update in that physical timestep. `$rootio` has no separately attributed live handle in this checkpoint.

The next bounded phase check should deliberately produce a same-physical-time transition and capture both internal and top live handles before and after `ReadOnly`, with an independent event record and exact tool/source pins. It should classify whether the backend exposes a transient and whether the waveform retains it. General generated-wrapper aliases, cross-backend semantics, consumer wiring and a default trace format remain separate M2-OBS gaps.
