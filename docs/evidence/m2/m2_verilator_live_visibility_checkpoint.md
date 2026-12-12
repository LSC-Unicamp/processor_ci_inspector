# M2-OBS Verilator live internal visibility checkpoint

This opt-in checkpoint used clean Inspector descendant `e1f248a` of `7175a26`.
It made one small Verilator build and one Cocotb run. The focused end-to-end
pytest passed: **1 passed in 10.56 s**. The simulator subprocess took
10.242 s, below its 90 s cap. Its disposable machine-readable report is
`/tmp/m2-verilator-live-visibility-run/test_m2_verilator_live_visibil0/checkpoint.json`.

```sh
M2_VERILATOR_LIVE=1 PYTHONDONTWRITEBYTECODE=1 /tmp/hdl4b-cocotb-2.1/bin/python -m pytest -q -s tests/test_m2_verilator_live_visibility.py --basetemp=/tmp/m2-verilator-live-visibility-run
```

The exact `make` argv saved in the report was:

```text
make -f /tmp/m2-verilator-live-visibility-run/test_m2_verilator_live_visibil0/verilator/scratch/Makefile regression SIM_ARGS=--trace COCOTB_HDL_TIMEUNIT=1ns COCOTB_HDL_TIMEPRECISION=1ps COCOTB_RESULTS_FILE=/tmp/m2-verilator-live-visibility-run/test_m2_verilator_live_visibil0/verilator/scratch/cocotb.xml
```

The forwarding launcher recorded the effective compile argv as the following
argument sequence. The report retains it as an array, along with three
read-only Verilator version queries. It has exactly one `--trace-fst`, plus
`--vpi`, `--public-flat-rw`, `--trace-structs`, and `--trace-underscore`.
The run option `SIM_ARGS=--trace` produced `dump.fst`.

```text
verilator -cc --exe -Mdir sim_build --top-module processorci_top +1800-2017ext+.sv -Wno-fatal -Wno-lint --trace --trace-structs --trace-underscore -DSIMULATION --trace-fst --timescale 1ns/1ps --vpi --public-flat-rw --prefix Vtop -o Vtop -LDFLAGS "-Wl,-rpath,/tmp/hdl4b-cocotb-2.1/lib/python3.13/site-packages/cocotb/libs -L/tmp/hdl4b-cocotb-2.1/lib/python3.13/site-packages/cocotb/libs -lcocotbvpi_verilator" /tmp/m2-verilator-live-visibility-run/test_m2_verilator_live_visibil0/verilator/parity_core.sv /tmp/m2-verilator-live-visibility-run/test_m2_verilator_live_visibil0/verilator/wrappers/internal/ahblite_to_wishbone.sv /tmp/m2-verilator-live-visibility-run/test_m2_verilator_live_visibil0/verilator/wrappers/internal/axi4lite_to_wishbone.sv /tmp/m2-verilator-live-visibility-run/test_m2_verilator_live_visibil0/verilator/wrappers/internal/axi4_to_wishbone.sv /tmp/m2-verilator-live-visibility-run/test_m2_verilator_live_visibil0/verilator/wrappers/parity_wrapper.sv /tmp/hdl4b-cocotb-2.1/lib/python3.13/site-packages/cocotb/share/lib/verilator/verilator.cpp
```

Pinned executables were `/usr/bin/verilator` (`Verilator 5.054 2026-11-01 rev
v5.054`), `/usr/bin/fst2vcd`, and isolated
`/tmp/hdl4b-cocotb-2.1/bin/python` and `bin/cocotb-config` (Cocotb `2.1.0`).
The test checked them before constructing the fixture. It reused the existing
SystemVerilog core, wrapper, config construction, and source oracle byte for
byte. It wrote a new Cocotb test module into the disposable fixture only.

| Input or artifact | SHA-256 | Size |
| --- | --- | ---: |
| SystemVerilog core | `c5ae5537ca8eebc339b1058ccc6719a87efe3c02a5c64b3d386e3b2fbd510baf` | — |
| SystemVerilog wrapper | `942c262e5d7090213f904edc7d6336669886969f3c1b62fb8cd7490a76cdc827` | — |
| Verilator config | `01ca1e33fe490e178f4abb113d472509060f35df8f6185ac89894314c04bdff3` | — |
| New Cocotb module | `9f404061b4126b0310dea4c00cf29ef7d19ec868d9d74a43c8fa6dada371a841` | — |
| Generated Makefile | `c15b18b6860f83620b21d666d1c0648dbb20be00cac8fa4b9e0bbca552e0b305` | — |
| Same-run FST | `150f3c945a6b3bcaeecdba1bd842ec31956128e2f683cd07f9ce30981977e308` | 679 bytes |
| Converted VCD | `0e8a436ffba406b279978ebd20380c2cc3cd6a825d91f117cc99c33bb8b28680` | 1,077 bytes |

The XML had one testcase, zero failures, and zero errors. The `fst2vcd`
invocation was `/usr/bin/fst2vcd <same-run dump.fst>`; it returned zero.
The converted VCD declared `$timescale 1ps`. The parser required a unique
exact declaration for each source path, width 8, range `[7:0]`, and distinct
identifiers. These mapped to `processorci_top.u_core.internal_word` (`-`),
`processorci_top.u_core.words.words[0]` (`.`), and
`processorci_top.u_core.words.words[1]` (`/`). The extra `words` level is
VCD's `sv_array words` scope. The source array declares indices 0 to 1; live
Cocotb exposed its range as `[0, 1]`, and each element had declared width 8.

At both actual Cocotb `ReadOnly` samples, the top ports were independently
asserted. At 5,000 ps they read clock `1`, reset `1`, input `00000000`, output
`00000000`; at 15,000 ps they read clock `1`, reset `0`, input `10100011`,
output `10100011`. The table contains **actual live bits** and same-run
settled FST bits, not logged oracle constants. Each row was classified
`visible with exact bits`; all six path/index/width identities were verified.

| Live handle | 5,000 ps live / FST | 15,000 ps live / FST | FST known mask at both times |
| --- | --- | --- | --- |
| `processorci_top.u_core.internal_word` | `00000000` / `00000000` | `10100011` / `10100011` | `11111111` |
| `processorci_top.u_core.words[0]` | `00000000` / `00000000` | `10100011` / `10100011` | `11111111` |
| `processorci_top.u_core.words[1]` | `01010101` / `01010101` | `01011100` / `01011100` | `11111111` |

Thus Verilator 5.054 with Cocotb 2.1.0 exposed all three pinned internal
SystemVerilog handles live through VPI/GPI for this fixture at these two
`ReadOnly` checkpoints. Every visible value matched both the source oracle
and its same-run FST value. The all-one FST masks are only two-state evidence;
they do not prove `X/Z/U` handling. Matching values do not establish source
alias identity or delta/`ReadOnly` phase equivalence with the settled VCD
reader. This checkpoint does not choose a production reader or fallback, a
default format, or entry into M3. `M2-OBS` remains Open with its frozen 21 IDs.
