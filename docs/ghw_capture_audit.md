# Bounded GHDL GHW capture and reader audit

This is one synthetic availability probe on base `0dafe40` (2026-12-10),
not a format selection or live/wave equivalence acceptance. The master M2
observation boundary calls for timestamp and sampling phase, known/unknown
mask, source identity and visibility status; its GHDL candidate is GHW. The
HDL plan also requires preserving native VHDL hierarchy and treating missing
array/record visibility as partial evidence. The existing
`tests/test_neutral_ghdl_observation.py` supplies a four-source native GHDL
fixture and Cocotb reset/two-fetch assertions, with no waveform in that test.

## Fixture and commands

I wrote the test module's `SUPPORT_PKG`, `AUX_PKG`, `SUPPORT_FETCH_PKG`,
`SAMPLE_CORE`, and `WRAPPER` strings into a temporary directory, retaining its
neutral configuration and generated Makefile. In that temporary copy only, I
added `u_core.words`, a two-element array of 8-bit vectors (`words(0)` follows
`instr`, `words(1)` is `10100011`), and `u_core.bundle`, a record with `valid`
and 8-bit `word` following `done` and `instr`. Cocotb's existing assertions
remained intact; phase logs recorded wrapper port values after `ReadOnly`.
The temporary run directory was
`/tmp/inspector-ghw-audit-pk120npr/scratch`. It is a diagnostic artifact,
not a repository input or committed fixture.

Tools: `/usr/bin/ghdl` reported **6.0.0 (tarball), Dunoon, mcode JIT**;
`/tmp/inspector-hdl3a-cocotb-210/bin/cocotb-config --version` reported
**2.1.0**. `/usr/bin/ghwdump` has no `--version` option (it prints an
invalid-option error), so its standalone version was not identifiable; it is
the installed reader used below. Python imported Cocotb 2.1.0 from that
isolated environment.

The bounded successful invocation (under `timeout 60s`) was:

```sh
PATH=/tmp/inspector-hdl3a-cocotb-210/bin:$PATH \
PYTHONPATH=/tmp/inspector-ghw-audit-pk120npr \
timeout 60s make -f /tmp/inspector-ghw-audit-pk120npr/scratch/Makefile \
  regression SIM_ARGS=--wave=trace.ghw \
  COCOTB_RESULTS_FILE=/tmp/inspector-ghw-audit-pk120npr/scratch/cocotb.xml
```

The generated Makefile analysed the selected sources with `ghdl -a --std=08
-fexplicit` in `support`, `aux`, `support`, `work` order; imported the native
wrapper with `ghdl -i`, and elaborated `processorci_top` with `ghdl -m`.
Its actual simulator command was:

```sh
/usr/bin/ghdl -r --std=08 -fexplicit --time-resolution=ps \
  --workdir=sim_build -Psim_build --work=work processorci_top \
  --vpi=/tmp/inspector-hdl3a-cocotb-210/lib/python3.13/site-packages/cocotb/libs/libcocotbvpi_ghdl.so \
  --wave=trace.ghw
```

The single Cocotb test passed (`TESTS=1 PASS=1 FAIL=0 SKIP=0`) at 60 ns.
The GHW file was **1,260 bytes**. Reader commands were `ghwdump -h -t
trace.ghw` for types/hierarchy, `ghwdump -H -T -s trace.ghw` for full
paths/timed values, and `ghwdump -v -T -f 1 -s trace.ghw` for a filtered
clock check. The verbose reader reported **12 scopes, 24 signals, 68 signal
elements**. A first invocation with `GHDL_RUN_ARGS=--wave=trace.ghw` failed:
the Cocotb Makefile places that variable before the top unit and GHDL said
`unknown command option '--wave=trace.ghw'` and to place simulation options
after the top unit. `SIM_ARGS` supplies the required placement.

## Visibility and phase values

`ghwdump -H -T -s` named `/processorci_top/sys_clk` (#1), `sys_rst` (#2),
`mem_req` (#3), `mem_addr` (#4-#7), `core_instr` (#21-#28) and
`core_fetch_done` (#29). It also named `/processorci_top/u_core/pc`
(#30-#33), `instr` (#34-#41), `busy` (#42), `done` (#43), `words`
(#44-#59), and `bundle` (#60-#68). The type listing retained the array
range `0 to 1`, vector range `7 downto 0`, and record fields `valid` and
`word`. The timed value listing itself prints only numbered scalar elements;
array indices and record field names require combining element order with
the type/hierarchy listing. Wrapper and child ports share element IDs, so
these aliases must not be counted as independent observations.

| Cocotb phase | Cocotb time | GHW reader time label | `clk rst req addr instr done` from both |
| --- | ---: | ---: | --- |
| reset hold (third edge) | 20 ns | `20000 fs` | `1 1 0 0000 00000000 0` |
| first request | 30 ns | `30000 fs` | `1 0 1 0000 00000000 0` |
| first response | 40 ns | `40000 fs` | `1 0 0 0001 10100011 1` |
| second request | 50 ns | `50000 fs` | `1 0 1 0001 10100011 1` |
| second response | 60 ns | `60000 fs` | `1 0 0 0010 01011100 1` |

The values above are the final listed values at each timestamp, matching
Cocotb's `ReadOnly` observations. At 40 ns, the internal `pc`/`instr` were
`0001`/`10100011`, `words` flattened to
`10100011 10100011`, and `bundle` to `1 10100011`; at 60 ns they were
`0010`/`01011100`, `01011100 10100011`, and `1 01011100`.
The reader also showed startup `U` values and subsequent known `0`/`1`
values, so unknown states are present rather than silently zeroed in this
fixture.

**Time limitation:** GHDL was run with `--time-resolution=ps`; Cocotb logged
the first request at 30 ns (30,000 ps), whereas `ghwdump -T` printed
`Time is 30000 fs`. Its numeric ticks aligned with picoseconds here, but its
literal `fs` unit would place that event at 30 ps. This probe cannot establish
whether the GHW file's time unit is encoded correctly and `ghwdump` labels it
incorrectly, or whether this capture/reader combination has another scaling
issue. A shared observation reader must verify timestamp units independently
before using these values as timed evidence. `ghwdump` also has no stable
structured identity/value API established by this CLI probe; range and field
mapping, alias handling, and delta-cycle/sampling-phase equivalence remain
unverified. This result supports GHW capture and basic visibility only.
