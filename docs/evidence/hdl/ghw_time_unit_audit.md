# M2 GHW time-unit audit

This resolves the time limitation in [the capture audit](ghw_capture_audit.md)
for the installed GHDL 6.0.0 mcode writer. **GHW stores simulation-time
integers but does not encode their physical unit in its header.** The unit
comes from the GHDL run's `--time-resolution` (or another independently
established effective resolution). `ghwdump` 6.0.0 labels every timestamp
`fs` even when the run uses picoseconds. Matching its numbers to Cocotb is
not a valid unit test. A GHW file without a trustworthy resolution record has
**unknown time unit** and must not become timed M2 evidence.

## Reproducible two-run fixture

Tools on 2026-12-10: `/usr/bin/ghdl --version` printed `GHDL 6.0.0
(tarball) [Dunoon edition]`, mcode JIT, GNAT 15.2.1; `/tmp/inspector-hdl3a-cocotb-210/bin/cocotb-config
--version` printed `2.1.0`. Python was
`/tmp/inspector-hdl3a-cocotb-210/bin/python` (3.13). The installed GHW
writer/reader source is under `/usr/src/debug/ghdl/ghdl-6.0.0/`; this is a
reference to the actual installed version, not to `ghwdump` as the unit
authority. Each bounded simulator invocation below took under one second,
with a 60-second kill limit and no real core.

The temporary source `/tmp/ghw-time-unit-audit/time_probe.vhd` was:

```vhdl
library ieee;
use ieee.std_logic_1164.all;
entity time_probe is
  port (clk : in std_logic; edges : out natural);
end entity;
architecture rtl of time_probe is
  signal n : natural := 0;
begin
  process(clk)
  begin
    if rising_edge(clk) then n <= n + 1; end if;
  end process;
  edges <= n;
end architecture;
```

The temporary Cocotb module
`/tmp/ghw-time-unit-audit/test_time_probe.py` was:

```python
import cocotb
from cocotb.triggers import Timer, ReadOnly
from cocotb.utils import get_sim_time

@cocotb.test()
async def known_edges(dut):
    dut.clk.value = 0
    for index in range(3):
        await Timer(5, unit="ns")
        dut.clk.value = 1
        await Timer(1, unit="ps")
        await ReadOnly()
        ns = get_sim_time(unit="ns")
        count = int(dut.edges.value)
        dut._log.info("EDGE %d time_ns=%s edges=%d", index + 1, ns, count)
        assert ns == 5 + 10 * index + 0.001
        assert count == index + 1
        if index != 2:
            await Timer(4999, unit="ps")
            dut.clk.value = 0
```

Exact commands for the two completed captures, one per `unit=ps` and
`unit=fs` in separate directories
(the VPI and PyGPI paths are from the isolated Cocotb 2.1.0 installation):

```sh
for unit in ps fs; do
  mkdir -p /tmp/ghw-time-unit-audit/$unit
  (
    cd /tmp/ghw-time-unit-audit/$unit
    ghdl -a --std=08 ../time_probe.vhd
    ghdl -m --std=08 time_probe
    GPI_USERS="$(/tmp/inspector-hdl3a-cocotb-210/bin/python -m cocotb_tools.config --libpython);$(/tmp/inspector-hdl3a-cocotb-210/bin/python -m cocotb_tools.config --pygpi-entry-point)" \
    PYGPI_PYTHON_BIN=/tmp/inspector-hdl3a-cocotb-210/bin/python \
    PATH=/tmp/inspector-hdl3a-cocotb-210/bin:$PATH \
    PYTHONPATH=/tmp/ghw-time-unit-audit \
    COCOTB_TEST_MODULES=test_time_probe COCOTB_TOPLEVEL=time_probe \
    COCOTB_TOPLEVEL_LANG=vhdl COCOTB_RESULTS_FILE=results.xml \
    timeout 60s ghdl -r --std=08 --time-resolution=$unit time_probe \
      --vpi=/tmp/inspector-hdl3a-cocotb-210/lib/python3.13/site-packages/cocotb/libs/libcocotbvpi_ghdl.so \
      --wave=trace.ghw >run.log 2>&1
  )
done
```

Both Cocotb tests reported `TESTS=1 PASS=1 FAIL=0 SKIP=0`. Their named
`EDGE 1/2/3` logs had `time_ns=5.001/15.001/25.001` and
`edges=1/2/3`, respectively. The edge transitions themselves occurred at
5, 15 and 25 ns; the 1 ps delay allows the incremented count to settle
before `ReadOnly`.

## Independent byte inspection

`xxd -l 16 /tmp/ghw-time-unit-audit/{ps,fs}/trace.ghw` showed the same
header bytes in both files:

```text
47 48 44 4c 77 61 76 65 0a 10 00 01 01 04 01 00
 G  H  D  L  w  a  v  e  LF
```

In the installed writer,
`src/grt/grt-waves.adb:318-334` (`Write_File_Header`) writes the magic,
header length 16, version 0.1 and size/order bytes, followed by
`-- TODO: add time resolution.` Thus bytes 0x00-0x0f carry no time unit.
The same writer's `Write_Snapshot` at lines 1697-1710 writes `SNP\0`, four
zero bytes, then `Current_Time` as a native 64-bit integer. `Wave_Cycle`
at lines 1810-1820 writes `CYC\0`, initial 64-bit time, then signed LEB128
time differences. The installed reader's `ghw/ghwdump.c:290-295` prints
`hp->snap_time` with a hard-coded `fs` suffix; that suffix is not read
from the file.

The raw `SNP\0` section starts at offset **0xfa** in each file; bytes
0xfe-0x101 are zero and bytes 0x102-0x109 are the zero initial time.
The raw `CYC\0` section starts at **0x111**; bytes 0x115-0x11c are its
zero initial time. The signed LEB128 deltas for the three rising edges
occur at these offsets:

| Run | First / second / third delta offsets | Delta bytes | Decoded delta at each edge | Cocotb edge times | Inferred tick |
| --- | --- | --- | ---: | --- | --- |
| `--time-resolution=ps` | `0x120 / 0x130 / 0x140` | `88 27` | 5,000 | 5 / 15 / 25 ns | 1 ps |
| `--time-resolution=fs` | `0x120 / 0x135 / 0x14a` | `c0 96 b1 02` | 5,000,000 | 5 / 15 / 25 ns | 1 fs |

For example, signed LEB128 `88 27` has payloads 8 and 39, yielding
`8 + 39*128 = 5000`; `c0 96 b1 02` yields 5,000,000. The three
edge deltas follow the preceding 0, 10 and 20 ns transitions, yielding
absolute GHW tick times 5,000 / 15,000 / 25,000 in the ps run and
5,000,000 / 15,000,000 / 25,000,000 in the fs run. The exact byte
inspection command was `xxd /tmp/ghw-time-unit-audit/$unit/trace.ghw`.
The `ps` file was 428 bytes, the `fs` file 441 bytes. These are raw GHW
bytes interpreted using the installed writer's encoding, independently of
`ghwdump` and without a VCD comparison. The two resolutions produce a
1,000-fold change in integer ticks for identical 5 ns edges, with no
unexplained scaling.

As a **diagnostic only**, `ghwdump -T -s trace.ghw` printed `Time is 5000
fs` in the ps run and `Time is 5000000 fs` in the fs run for the first
edge. Its ps-run label would imply 5 ps and is false for the Cocotb event.
The reader is therefore unsuitable as the shared time-unit authority.

## Disposition and limits

The capture audit's `30000 fs` label on a `--time-resolution=ps` run is
explained: the numeric time is 30,000 **ps**, and the reader suffix is
hard-coded. This conclusion depends on the recorded simulator resolution,
the raw GHW integers and the independent Cocotb edge schedule. A consumer
must take the effective resolution from trusted run metadata, validate it
against an independent timed fixture, and scale integer times exactly.
Absent or ambiguous resolution means **unknown unit**; reject timed
observation. A malformed header, impossible time encoding, or conflict
between raw ticks and known physical edges means **malformed/conflicting
capture**; reject it rather than choosing a plausible scale. This audit
does not implement a parser or establish delta-cycle phase equivalence,
full hierarchy visibility, or portability to other GHDL versions.
Preflight invocations with missing `GPI_USERS` initialized no Cocotb test;
an initial scheduling typo then failed at the second edge. The fixture
above is the corrected version used in the two completed captures.
