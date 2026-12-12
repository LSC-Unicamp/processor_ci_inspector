# M2-OBS GHDL live internal visibility checkpoint

This is one opt-in evidence checkpoint on the existing frozen `M2-OBS` row. The
focused test passed with one GHDL/GHW build and one Cocotb run. `M2-OBS` stays
Open; this result makes no default format choice and changes no 21-gate count
or accepted GNU-null policy.

## Reproduction and pins

The single simulator command was issued by this focused pytest invocation:

```sh
M2_GHDL_LIVE=1 PYTHONDONTWRITEBYTECODE=1 /tmp/hdl4b-cocotb-2.1/bin/python -m pytest -q -s tests/test_m2_ghdl_live_visibility.py --basetemp=/tmp/m2-ghdl-live-visibility-run
```

Pytest reported `1 passed in 1.04s`. The `make` subprocess took 0.7531 s,
under its 90-second wall cap. Its exact argv was:

```text
make -f /tmp/m2-ghdl-live-visibility-run/test_m2_ghdl_live_visibility0/ghdl/scratch/Makefile regression SIM_ARGS=--wave=trace.ghw COCOTB_HDL_TIMEUNIT=1ns COCOTB_HDL_TIMEPRECISION=1ps COCOTB_RESULTS_FILE=/tmp/m2-ghdl-live-visibility-run/test_m2_ghdl_live_visibility0/ghdl/scratch/cocotb.xml
```

The captured `/usr/bin/ghdl` argv, in order, was:

```text
--version
-a --std=08 --workdir=sim_build -Psim_build --work=work /tmp/m2-ghdl-live-visibility-run/test_m2_ghdl_live_visibility0/ghdl/parity_core.vhd
-i --std=08 --workdir=sim_build --work=work /tmp/m2-ghdl-live-visibility-run/test_m2_ghdl_live_visibility0/ghdl/wrappers/parity_wrapper.vhdl
-m --std=08 --workdir=sim_build -Psim_build --work=work processorci_top
-r --std=08 --time-resolution=ps --workdir=sim_build -Psim_build --work=work processorci_top --vpi=/tmp/hdl4b-cocotb-2.1/lib/python3.13/site-packages/cocotb/libs/libcocotbvpi_ghdl.so --wave=trace.ghw
```

`/usr/bin/ghdl --version` starts `GHDL 6.0.0 (tarball) [Dunoon edition]`.
The reader was `/usr/bin/ghwdump`. Both
`/tmp/hdl4b-cocotb-2.1/bin/cocotb-config --version` and the isolated
`bin/python` import reported Cocotb `2.1.0`; that environment's `bin` was
first on `PATH`. The system Cocotb 2.0.1 was not used. The XML has one test,
zero failures, and zero errors. The 803-byte GHW trace has SHA-256
`de5e1f1ab1fb901080288b4822ccc0eac97b43312861045d95dc531e19319427`.

| Input | SHA-256 |
| --- | --- |
| Exact VHDL core from `test_m2_cross_format_parity.py` | `34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0` |
| Exact VHDL wrapper | `f6e9da8e0522937d504606e5273360d8b85b9ba11d5c7e6fee5608533fb15284` |
| Unchanged ordered-source/top/flags config | `8f5ac0230bcca793d2b7994a1f2220bc762e1006178cb930ded0c6864d2e154a` |
| New Cocotb module | `64efcb78f2c4a802d6ba33361bf013a1c78f98564a5d44d8b49602f3c27d3e28` |
| Generated Makefile | `2fd8f6175abb4a4edf165df06925816f75d89a5df809cb6ef0f45f9c232a0d65` |

The config retains source `parity_core.vhd`, elaboration top `parity_core`,
wrapper top `processorci_top`, and the generated `--std=08` plus
`--time-resolution=ps` GHDL options. Physical time comes solely from the
captured effective `ghdl -r --time-resolution=ps`; `ghwdump`'s `fs` text suffix
was not used as a physical-time unit. Pure negative checks rejected both a
missing time-resolution flag and an added conflicting `fs` flag.

## ReadOnly results

The live log records `get_sim_time(unit='ps')` exactly as 5000 and 15000,
both with phase `ReadOnly`. At 5000 ps the asserted top ports were
`sys_clk=1`, `sys_rst=1`, `data_in=00000000`, `data_out=00000000`; at 15000 ps
they were `1`, `0`, `10100011`, `10100011`. These were actual port reads.

Each requested internal handle was **visible with exact bits** at both times.
The live paths, widths, and index range came from Cocotb handles. The GHW
paths, type, and spans came from same-run `/usr/bin/ghwdump -H -t`, and values
from `/usr/bin/ghwdump -H -T -s`. The GHW hierarchy declares
`word_array (0 to 1)` of `std_ulogic_vector (7 downto 0)`, establishing the
element split. All live and GHW values below are equal:

| Source field and Cocotb path | GHW path and bit IDs | 5000 ps live = GHW | 15000 ps live = GHW | Known mask at each time |
| --- | --- | --- | --- | --- |
| `internal_word`, `processorci_top.u_core.internal_word` | `/processorci_top/u_core/internal_word`, `#19–#26` | `00000000` | `10100011` | `11111111` |
| `words(0)`, `processorci_top.u_core.words[0]` | `/processorci_top/u_core/words`, `#27–#34` | `00000000` | `10100011` | `11111111` |
| `words(1)`, `processorci_top.u_core.words[1]` | `/processorci_top/u_core/words`, `#35–#42` | `01010101` | `01011100` | `11111111` |
| `sentinel`, `processorci_top.u_core.sentinel` | `/processorci_top/u_core/sentinel`, `#43–#50` | `UUUUUUUU` | `UUUUUUUU` | `00000000` |

The Cocotb `words` handle reported the exact index range `[0, 1]`, and each
element reported eight bits. The source sets the two words at the reset and
free rising edges; `data_in=0xA3` at the latter. The sentinel has no
assignment, so `U` remains unknown and is never treated as zero. The live
and GHW fields matched the source oracle at both checkpoints. The JSON live
records and comparison details are in the disposable
`/tmp/m2-ghdl-live-visibility-run/test_m2_ghdl_live_visibility0/checkpoint.json`;
the Cocotb log and XML are in its `ghdl/scratch` directory. After the run, a
host-side path identity guard was tightened in the test; it does not alter
the captured fixture or Cocotb module, and no second simulator run occurred.
Supervisor review re-extracted the saved 803-byte GHW and verified all eight
live path, index, width, bit-value and GHW-path comparisons. The host-side
test now requires exact value agreement for every visible handle. The focused
end-to-end pytest result belongs to the preceding guard revision; the revised
guard was validated from saved artifacts without another simulator run.

This establishes usable live reads for these four internal handles under
GHDL 6.0.0/Cocotb 2.1.0 for this fixture and these `ReadOnly` checkpoints.
Later reader work can consider this specific live fallback only where it
verifies source, index, width, time, and unknown-bit handling. The installed
GHW reader previously omitted a demonstrated same-timestamp delta transient;
agreement at these settled timestamps does not establish full phase
equivalence. The wrapper port map explains candidate aliases but equal values
do not establish alias identity. No real processor or other simulator was run.
