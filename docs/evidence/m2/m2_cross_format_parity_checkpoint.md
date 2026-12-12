# M2-OBS same-fixture FST/GHW parity checkpoint

This is one bounded checkpoint on clean Inspector descendant `f66e368` of the
`b489465` base. The only owned files are this document and
`tests/test_m2_cross_format_parity.py`. No default waveform format is selected,
no production reader is added, and the frozen 21-gate denominator is unchanged.
One Verilator/FST build and one GHDL/GHW build ran serially; each invoked one
Cocotb test and finished within the 90-second wall cap. The focused pytest
invocation was:

```sh
M2_CROSS_FORMAT=1 /tmp/hdl4b-cocotb-2.1/bin/python -m pytest -q -s \
  tests/test_m2_cross_format_parity.py --basetemp=/tmp/m2-cross-parity-run
```

Both simulator runs and both Cocotb XML cases succeeded. The first pytest
attempt failed in the fixture-specific reader extraction: the FST VCD places
array elements under a `sv_array words` scope, and `ghwdump` quotes logic
values. After fixing those extraction patterns, a read-only recheck of the
**same saved traces** returned all 14 expected known-value matches and
`UUUUUUUU` for the GHW sentinel at both checkpoints. No third simulator build
or second Cocotb run was made. The test file contains the corrected
extraction; its end-to-end pytest result after that edit has not been rerun.
The saved `checkpoint.json` is the **pre-fix failed extraction** and still
contains unresolved rows; it is not a corrected result artifact. The
supervisor independently imported the committed parser functions, read the
saved `dump.vcd`, ran `ghwdump -H -t` and `ghwdump -H -T -s` on the saved GHW,
and compared both parser outputs to the source-defined `EXPECTED` values:
**14/14 equal**, no failed fields, sentinel `UUUUUUUU` at both timestamps,
and FST `$timescale 1ps`. This was a reader-only check with no simulator
invocation. It does not turn the failed full pytest into a pass.

The read-only recheck is reproducible while the saved scratch traces remain:

```sh
PYTHONDONTWRITEBYTECODE=1 /tmp/hdl4b-cocotb-2.1/bin/python - <<'PY'
import importlib.util
import subprocess
from pathlib import Path

path = Path('tests/test_m2_cross_format_parity.py')
spec = importlib.util.spec_from_file_location('m2_parity', path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
root = Path('/tmp/m2-cross-parity-run/test_m2_same_fixture_fst_ghw_p0')
vcd = (root / 'verilator/scratch/dump.vcd').read_text()
ghw = root / 'ghdl/scratch/trace.ghw'
hierarchy = subprocess.check_output(['ghwdump', '-H', '-t', str(ghw)], text=True)
timed = subprocess.check_output(['ghwdump', '-H', '-T', '-s', str(ghw)], text=True)
fst_values, _ = module._vcd(vcd)
ghw_values = module._ghw(hierarchy, timed)
for tick, fields in module.EXPECTED.items():
    for field, expected in fields.items():
        assert fst_values[field]['values'][tick] == expected
        assert ghw_values[field]['values'][tick] == expected
assert list(ghw_values['sentinel']['values'].values()) == ['UUUUUUUU'] * 2
print('14/14 known settled values; GHW sentinel U at both checkpoints')
PY
```

## Pins, inputs, and build evidence

| Component | Executable and verified version |
| --- | --- |
| Verilator | `/usr/bin/verilator`, `Verilator 5.054 2026-11-01 rev v5.054` |
| GHDL | `/usr/bin/ghdl`, `GHDL 6.0.0 (tarball) [Dunoon edition]` |
| FST reader | `/usr/bin/fst2vcd` |
| GHW reader | `/usr/bin/ghwdump` |
| Cocotb | `/tmp/hdl4b-cocotb-2.1/bin/cocotb-config` and `bin/python`, both `2.1.0`; this isolated environment was placed first on `PATH` |

The test writes byte-for-byte copies of its four source/wrapper
constants and one shared Cocotb module. SHA-256 values from this run:

| File | SHA-256 |
| --- | --- |
| SystemVerilog core | `c5ae5537ca8eebc339b1058ccc6719a87efe3c02a5c64b3d386e3b2fbd510baf` |
| SystemVerilog wrapper | `942c262e5d7090213f904edc7d6336669886969f3c1b62fb8cd7490a76cdc827` |
| Verilator config | `01ca1e33fe490e178f4abb113d472509060f35df8f6185ac89894314c04bdff3` |
| VHDL core | `34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0` |
| VHDL wrapper | `f6e9da8e0522937d504606e5273360d8b85b9ba11d5c7e6fee5608533fb15284` |
| GHDL config | `8f5ac0230bcca793d2b7994a1f2220bc762e1006178cb930ded0c6864d2e154a` |
| Shared Cocotb module | `0cc555e1f82b1617859c38d5c33f79f887e1726124591d7ea70d52246ca6bbdd` |

The wrapper maps are exact source facts: SystemVerilog
`.clk(sys_clk), .rst(sys_rst), .data_in(data_in), .data_out(data_out)` and
VHDL `clk => sys_clk, rst => sys_rst, data_in => data_in, data_out => data_out`.
Both cores assign the same reset/free-edge values to `internal_word`, the
ordered array indices 0 and 1, and `data_out`. The VHDL core additionally
leaves `sentinel : std_logic_vector(7 downto 0)` unassigned. The Cocotb test
asserted the 5,000/15,000 ps times and the four wrapper port values at each
`ReadOnly` checkpoint before waveform reading; internal values were checked
against the source-defined oracle in the reader recheck. Cocotb did not
independently assert internal array handles in this run, so the evidence for
internal cells is source plus traces rather than a third live observation.

The generated Makefiles were not edited. Their hashes were
`742f4c0d5d143189c2868b9de599b9c6ed5bc0bb804114c15e2df798b9cdbdb2`
(Verilator) and
`4f792f2a40438c541b14cd07f307904e9a549cf282a656152d159fffd7c33cfc`
(GHDL). The Verilator neutral config carried
`tool_options.simulation.flags.verilator=["--trace-fst"]` exactly once; GHDL
used `SIM_ARGS=--wave=trace.ghw`.

The actual frontend arguments captured by the forwarding launchers were:

```text
verilator -cc --exe -Mdir sim_build --top-module processorci_top +1800-2017ext+.sv -Wno-fatal -Wno-lint --trace --trace-structs --trace-underscore -DSIMULATION --trace-fst --timescale 1ns/1ps --vpi --public-flat-rw --prefix Vtop -o Vtop -LDFLAGS "-Wl,-rpath,/tmp/hdl4b-cocotb-2.1/lib/python3.13/site-packages/cocotb/libs -L/tmp/hdl4b-cocotb-2.1/lib/python3.13/site-packages/cocotb/libs -lcocotbvpi_verilator" /tmp/m2-cross-parity-run/test_m2_same_fixture_fst_ghw_p0/verilator/parity_core.sv /tmp/m2-cross-parity-run/test_m2_same_fixture_fst_ghw_p0/verilator/wrappers/internal/ahblite_to_wishbone.sv /tmp/m2-cross-parity-run/test_m2_same_fixture_fst_ghw_p0/verilator/wrappers/internal/axi4lite_to_wishbone.sv /tmp/m2-cross-parity-run/test_m2_same_fixture_fst_ghw_p0/verilator/wrappers/internal/axi4_to_wishbone.sv /tmp/m2-cross-parity-run/test_m2_same_fixture_fst_ghw_p0/verilator/wrappers/parity_wrapper.sv /tmp/hdl4b-cocotb-2.1/lib/python3.13/site-packages/cocotb/share/lib/verilator/verilator.cpp
ghdl -a --std=08 --workdir=sim_build -Psim_build --work=work /tmp/m2-cross-parity-run/test_m2_same_fixture_fst_ghw_p0/ghdl/parity_core.vhd
ghdl -i --std=08 --workdir=sim_build --work=work /tmp/m2-cross-parity-run/test_m2_same_fixture_fst_ghw_p0/ghdl/wrappers/parity_wrapper.vhdl
ghdl -m --std=08 --workdir=sim_build -Psim_build --work=work processorci_top
ghdl -r --std=08 --time-resolution=ps --workdir=sim_build -Psim_build --work=work processorci_top --vpi=/tmp/hdl4b-cocotb-2.1/lib/python3.13/site-packages/cocotb/libs/libcocotbvpi_ghdl.so --wave=trace.ghw
```

These are the argv elements joined for display; the test captures the arrays.
Each `make -f <scratch>/Makefile regression` passed
`COCOTB_HDL_TIMEUNIT=1ns`, `COCOTB_HDL_TIMEPRECISION=1ps`, and a
backend-local `COCOTB_RESULTS_FILE`. Both returned 0. XML parsing found
exactly one testcase with zero failures and errors per backend. The capture
wall times were 10.369 s (Verilator) and 0.815 s (GHDL).

| Artifact | Size | SHA-256 |
| --- | ---: | --- |
| FST trace | 679 bytes | `95e34085810ddd294233588fd649cf11adb58089ea2c888403e1162824b2013a` |
| Converted VCD | 1,077 bytes | `b21e75b4828b52186e03627bfcd67caef9c91b130de238e95fe4b9ebf31feb92` |
| GHW trace | 803 bytes | `de5e1f1ab1fb901080288b4822ccc0eac97b43312861045d95dc531e19319427` |

Reader calls on those traces, all return code 0, were
`/usr/bin/fst2vcd <FST>` (0.00082 s),
`/usr/bin/ghwdump -H -t <GHW>` (0.00084 s), and
`/usr/bin/ghwdump -H -T -s <GHW>` (0.00087 s). The FST VCD declares
`$timescale 1ps`. GHW timestamps were converted using **only** the captured
unique `--time-resolution=ps` on the `ghdl -r` argv; the `fs` printed by
`ghwdump` is an unreliable label. A pure metadata check removed the resolution
argument and, separately, duplicated it with `--time-resolution=fs`; both
cases refused a GHW time unit, so timed parity must remain unresolved in those
conditions.

## Settled known-value comparison

The source-defined oracle, Cocotb wrapper-port assertions, FST/VCD, and GHW
settled values agree at exactly 5,000 and 15,000 ps. The rows below are the
complete known-value comparison, with each field 1 or 8 bits as shown.

| Named field | Width | 5,000 ps reset edge | 15,000 ps free edge | Disposition |
| --- | ---: | --- | --- | --- |
| `sys_clk` | 1 | `1` | `1` | equal |
| `sys_rst` | 1 | `1` | `0` | equal |
| `data_in` | 8 | `00000000` | `10100011` | equal |
| `data_out` | 8 | `00000000` | `10100011` | equal |
| `internal_word` | 8 | `00000000` | `10100011` | equal |
| `words[0]` | 8 | `00000000` | `10100011` | equal |
| `words[1]` | 8 | `01010101` | `01011100` | equal |

The VCD paths and identifiers are top ports `%`, `&`, `'`, `(` for the first
four rows, internal `processorci_top.u_core.internal_word` `-`, and
`processorci_top.u_core.words.words[0]` `.` / `words[1]` `/` under the
`sv_array words` scope. The FST/VCD has separate identifiers for `$rootio`,
wrapper, and core ports, even though the source wrapper connects them. GHW
lists `/processorci_top/sys_clk` `#1`, `sys_rst` `#2`, `data_in` `#3-#10`,
`data_out` `#11-#18`, internal `#19-#26`, and `words` `#27-#42`.
GHW repeats `#1-#18` through the core port paths: those exact shared IDs are
GHW port identity evidence. The GHW type records `word_array (0 to 1)` of
`std_ulogic_vector (7 downto 0)`, so `#27-#34` is index 0 and `#35-#42`
is index 1, bits 7 down to 0. This mapping is based on source/type/hierarchy,
not on matching values. No cross-format identifier equality is inferred.

The GHW sentinel is `UUUUUUUU` at both timestamps: known mask `00000000`,
unknown mask `11111111`. The FST mask comparison is **unsupported**, because
Verilator's two-state domain does not exercise VHDL `U` propagation. It is
not a failed parity row. No named internal array visibility failure occurred
in either trace. The source-level alias relation still needs source inspection;
FST/VCD identifiers alone do not establish it.

The waveform side is settled-at-timestamp only. Cocotb sampled during
`ReadOnly`, while neither reader proved a `ReadOnly` or delta-cycle tag.
Thus phase equivalence remains **unresolved**, including for the matching
values. This checkpoint shows that these reader commands can support the
settled known-value subset for this small fixture when source identity, array
shape, widths, and GHW run resolution are available. It does not establish
full `M2-OBS` closure, a production reader/fallback, or a default format.
