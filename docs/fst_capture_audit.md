# Bounded Verilator FST capture and reader audit

This is one synthetic M2 availability probe on base `6c14e44` (2026-12-10).
It establishes that an installed Verilator/Cocotb pair can produce an FST
readable by the installed `fst2vcd`. It does not establish M2 waveform/live
equivalence or select a shared format.

## Fixture, tools, and exact invocation

`tests/test_fst_capture_audit.py` constructs a `core-config/v1` schema 1.1.0
simulation job for `sample_core`, with the repository's neutral Makefile
projection and `processorci_top` wrapper. A reset edge sets an 8-bit internal
register and a two-element unpacked array; a second edge loads `8'hA3` and
its complement. The three required bridge stubs and memory file only satisfy
the wrapper layout. No real processor, reference CSV, or 202-row run applies.

Installed tools: `/usr/bin/verilator` reports **5.054 2026-11-01 rev v5.054**;
`/tmp/inspector-hdl3a-cocotb-210/bin/cocotb-config` reports **2.1.0**;
`/usr/bin/fst2vcd` converts the capture but provides no version option
(`--version` prints an unrecognized-option error). The host default Cocotb
is 2.0.1, so the pinned environment was placed first on `PATH`.

The neutral flag validator rejects `--trace-fst` in `tool_options` with
`ValueError: unsupported neutral verilator simulation flag: '--trace-fst'`.
That first fixture setup attempt stopped before any simulator invocation.
For the one completed run, the test inserted `--trace-fst` into the
**temporary generated Makefile** `COMPILE_ARGS` line, retaining all other
projected inputs. This is an exact Makefile projection diagnostic, not a
production code change. The focused invocation was:

```sh
FST_AUDIT=1 PATH=/tmp/inspector-hdl3a-cocotb-210/bin:$PATH \
  /tmp/inspector-hdl3a-cocotb-210/bin/python -m pytest -q \
  tests/test_fst_capture_audit.py --basetemp=/tmp/inspector-fst-audit-run
```

The test executed `make -f <scratch>/Makefile regression SIM_ARGS=--trace
COCOTB_HDL_TIMEUNIT=1ns COCOTB_HDL_TIMEPRECISION=1ps
COCOTB_RESULTS_FILE=<scratch>/cocotb.xml`, where `<scratch>` was
`/tmp/inspector-fst-audit-run/test_neutral_verilator_fst_cap0/scratch`.
The compile command recorded in `run.log` was:

```sh
/usr/bin/verilator -cc --exe -Mdir sim_build --top-module processorci_top \
  --trace-fst +1800-2017ext+.sv -Wno-fatal -Wno-lint --trace \
  --trace-structs --trace-underscore -DSIMULATION --timescale 1ns/1ps \
  --vpi --public-flat-rw --prefix Vtop -o Vtop \
  -LDFLAGS "-Wl,-rpath,/tmp/inspector-hdl3a-cocotb-210/lib/python3.13/site-packages/cocotb/libs -L/tmp/inspector-hdl3a-cocotb-210/lib/python3.13/site-packages/cocotb/libs -lcocotbvpi_verilator" \
  /tmp/inspector-fst-audit-run/test_neutral_verilator_fst_cap0/sample_core.sv \
  /tmp/inspector-fst-audit-run/test_neutral_verilator_fst_cap0/wrappers/internal/ahblite_to_wishbone.sv \
  /tmp/inspector-fst-audit-run/test_neutral_verilator_fst_cap0/wrappers/internal/axi4lite_to_wishbone.sv \
  /tmp/inspector-fst-audit-run/test_neutral_verilator_fst_cap0/wrappers/internal/axi4_to_wishbone.sv \
  /tmp/inspector-fst-audit-run/test_neutral_verilator_fst_cap0/wrappers/sample_wrapper.sv \
  /tmp/inspector-hdl3a-cocotb-210/lib/python3.13/site-packages/cocotb/share/lib/verilator/verilator.cpp
```

The run command was `sim_build/Vtop --trace
+MEMORY_HEX=/tmp/inspector-fst-audit-run/test_neutral_verilator_fst_cap0/wrappers/internal/memory.hex`.
The test reported `TESTS=1 PASS=1 FAIL=0 SKIP=0` at 15 ns. Reader invocation
was `fst2vcd <scratch>/dump.fst`, with stdout saved to
`<scratch>/dump.vcd`. It returned zero. The raw FST was **679 bytes**;
converted VCD was **1,077 bytes**. The fixture's explicit runtime limit was
120 seconds; the observed pytest run finished in 11.49 seconds.

## Observed visibility and time

The converted trace declares `$rootio` ports and
`processorci_top/{sys_clk,sys_rst,data_in,data_out}`. It also declares
`processorci_top.u_core.internal_word` and a `sv_array words` scope with
`words[0]` and `words[1]`, each 8 bits. Thus the top ports, one internal
register, and both unpacked array elements were visible to this reader.
The wrapper ports, `$rootio` ports, and core ports have distinct VCD
identifiers even where connected; this probe does not resolve their source
alias identity.

| Cocotb `ReadOnly` checkpoint | FST-to-VCD time | `clk rst data_in data_out internal_word words[0] words[1]` |
| --- | --- | --- |
| Reset edge | `#5000` | `1 1 00 00 00 00 55` |
| Transition edge | `#15000` | `1 0 A3 A3 A3 A3 5C` |

Cocotb logged the same values at 5,000 ps and 15,000 ps. The converted VCD
declares `$timescale 1ps`; its `#5000`, `#10000`, and `#15000` entries align
with the 5 ns reset edge, 10 ns input change, and 15 ns transition edge.
This establishes a 1 ps declared trace unit and matching times for these
two checkpoints. It does not measure the minimum distinguishable event
interval or prove finer time accuracy. At `#0`, the converted trace lists
zero values for the register and array before the reset edge; this 2-state
Verilator run did not exercise unknown bits, so unknown masks remain
unverified. FST/VCD changes at a timestamp are not tagged with Cocotb
`ReadOnly` phase or delta-cycle identity. The two matches here are final
listed values at their timestamps, not a phase equivalence proof.

The observed prerequisite is **available with a projection caveat**:
FST capture and diagnostic conversion work, but the neutral stage allowlist
does not currently accept `--trace-fst`. A shared reader still needs
structured identity, alias, unknown-mask and phase checks before waveform
evidence can be used for M2 acceptance.
