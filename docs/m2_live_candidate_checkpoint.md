# M2-OBS bounded live candidate checkpoint

One pinned GHDL 6.0.0 and Cocotb 2.1.0 run exercised the new adapter at two
`ReadOnly` checkpoints. `M2-OBS` stays Open. The 21 gate IDs and accepted GNU
body-only null policy are unchanged.

## Reproduction and pins

The exact focused invocation was:

```sh
M2_LIVE_ADAPTER=1 PYTHONDONTWRITEBYTECODE=1 /tmp/hdl4b-cocotb-2.1/bin/python -m pytest -q -s tests/test_m2_live_candidate_adapter.py -k pinned --basetemp=/tmp/m2-live-candidate-adapter-run
```

It reported `1 passed, 12 deselected in 1.12s` before the later pure-test
addition. The simulator subprocess was:

```text
make -f /tmp/m2-live-candidate-adapter-run/test_pinned_ghdl_live_adapter0/ghdl/scratch/Makefile regression SIM_ARGS=--wave=trace.ghw COCOTB_HDL_TIMEUNIT=1ns COCOTB_HDL_TIMEPRECISION=1ps COCOTB_RESULTS_FILE=/tmp/m2-live-candidate-adapter-run/test_pinned_ghdl_live_adapter0/ghdl/scratch/cocotb.xml
```

Actual tools: `/usr/bin/ghdl` reported `GHDL 6.0.0 (tarball) [Dunoon
edition]`; both isolated `cocotb-config` and Python reported `2.1.0`.
The captured effective GHDL argv, in order, was:

```text
--version
-a --std=08 --workdir=sim_build -Psim_build --work=work /tmp/m2-live-candidate-adapter-run/test_pinned_ghdl_live_adapter0/ghdl/parity_core.vhd
-i --std=08 --workdir=sim_build --work=work /tmp/m2-live-candidate-adapter-run/test_pinned_ghdl_live_adapter0/ghdl/wrappers/parity_wrapper.vhdl
-m --std=08 --workdir=sim_build -Psim_build --work=work processorci_top
-r --std=08 --time-resolution=ps --workdir=sim_build -Psim_build --work=work processorci_top --vpi=/tmp/hdl4b-cocotb-2.1/lib/python3.13/site-packages/cocotb/libs/libcocotbvpi_ghdl.so --wave=trace.ghw
```

The source, wrapper and config SHA-256 values were respectively
`34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0`,
`f6e9da8e0522937d504606e5273360d8b85b9ba11d5c7e6fee5608533fb15284`,
and `8f5ac0230bcca793d2b7994a1f2220bc762e1006178cb930ded0c6864d2e154a`.
The Cocotb module SHA-256 was
`c0b32e203c5ae1c5a258152822ffe7eb064788c7b6a480bf6c7d53081c1eb46f`;
the generated Makefile SHA-256 was
`6d6fea349dfdc68a4675fda788c6d8c0c714da0b9012abbd0a521046f6276575`.
The same run wrote an 803-byte GHW with SHA-256
`de5e1f1ab1fb901080288b4822ccc0eac97b43312861045d95dc531e19319427`.
The Cocotb XML has one test, zero failures and zero errors. The [saved
report](/tmp/m2-live-candidate-adapter-run/test_pinned_ghdl_live_adapter0/checkpoint.json),
[run log](/tmp/m2-live-candidate-adapter-run/test_pinned_ghdl_live_adapter0/ghdl/scratch/run.log),
and [XML](/tmp/m2-live-candidate-adapter-run/test_pinned_ghdl_live_adapter0/ghdl/scratch/cocotb.xml)
hold the full run evidence; these `/tmp` paths are disposable.

The host derived four `Binding` values through the accepted pinned source,
instance, live-path and trace-declaration provenance check before the run.
Only those reviewed fields, including the `[0, 1]` array range, were passed
to Cocotb. A caller's `source_verified=True` remains an assertion for other
cores.

## Candidate trace

The adapter awaited `ReadOnly()` once per checkpoint, checked the physical
time from `get_sim_time(unit='ps')`, then read the four exact live paths.
Every candidate had width 8 and `phase_verified=True`; indexed candidates
had the actual array range `[0, 1]`.

| Path under `processorci_top.u_core` | 5,000 ps | 15,000 ps |
| --- | --- | --- |
| `internal_word` | `00000000` | `10100011` |
| `words[0]` | `00000000` | `10100011` |
| `words[1]` | `01010101` | `01011100` |
| `sentinel` | `UUUUUUUU` | `UUUUUUUU` |

The paths reported by actual handles were exactly
`processorci_top.u_core.<field>` for each row. `select_observation` selected
each live candidate for its `ReadOnly` request. For `sentinel`, its known
mask was `00000000` at both checkpoints. A same-time settled GHW candidate
alone was rejected with `phase_mismatch` for the `ReadOnly` request. The
focused pure checks passed after the run; they exercise source, binding,
handle, path, index, width, bits, read, time and phase failures, plus reader
and selection reason retention.

Supervisor review removed the public `readonly` and `get_time_ps` callback
parameters so callers cannot substitute a no-op trigger while receiving
`phase_verified=True`. The adapter now always awaits Cocotb `ReadOnly` and
rejects a nonintegral picosecond time. The 15 pure checks passed after this
guard; the single pinned simulator run above preceded this narrow scheduling
wrapper change and was not rerun.

This proves the adapter's live `ReadOnly` capture and bounded structural
checks only for this GHDL fixture. It does not prove waveform delta
equivalence, general source-to-handle mapping or aliases, NVC or Verilator
live behavior, transition queries, module consumer wiring, or a default
trace format.
