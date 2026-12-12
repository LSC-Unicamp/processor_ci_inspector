# M2-OBS bounded GHW reader checkpoint

The source-only adapter in `src/ghw_observation_reader.py` returns a verified
`settled-at-timestamp` candidate for the measured GHDL subset. It does not
change the frozen `M2-OBS` status: **Open**. No simulator was run for this
checkpoint and no consumer was wired.

## Saved evidence and commands

The committed `tests/fixtures/m2_parity_ghdl.ghw` is a byte-for-byte copy of
the accepted GHDL live checkpoint's saved trace. It is 803 bytes, SHA-256
`de5e1f1ab1fb901080288b4822ccc0eac97b43312861045d95dc531e19319427`.
The VHDL core is the `VHDL_CORE` literal in
`tests/test_m2_cross_format_parity.py`, SHA-256
`34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0`.
The installed `/usr/bin/ghwdump` is SHA-256
`e2002e306735e33cff4826e0bb8178ea2c39bac51db6706e6d58c0a4f3cf0206`;
it exposes no reliable version string. A different or unavailable binary is
an unsupported dependency for this pinned check.

The bounded reader invokes these exact commands on that fixture:

```sh
/usr/bin/ghwdump -H -t tests/fixtures/m2_parity_ghdl.ghw
/usr/bin/ghwdump -H -T -s tests/fixtures/m2_parity_ghdl.ghw
```

The first output is 1,393 bytes, SHA-256
`2896055913ab5fa17a7fc5c76701343827892f56814056b6497f96d4e4f642bf`.
The second is 4,224 bytes, SHA-256
`5caa587de1b3d873aa02d160bde8de46b858ed64e4cacbb36211052f172825a1`.
The exact captured effective run argv supplying physical time is:

```text
/usr/bin/ghdl -r --std=08 --time-resolution=ps --workdir=sim_build -Psim_build --work=work processorci_top --vpi=/tmp/hdl4b-cocotb-2.1/lib/python3.13/site-packages/cocotb/libs/libcocotbvpi_ghdl.so --wave=trace.ghw
```

The adapter requires exactly one `--time-resolution=ps` and one GHW
`--wave=` capture option in that `ghdl -r` argv. Its physical tick is one
picosecond. The `fs` text printed by
`ghwdump` is ignored as a unit. The caller must provide a source-verified
`Binding`; the adapter verifies the selected hierarchy path, GHDL type,
array range, eight-bit span, MSB-first numbering and exact binding IDs.
Supervisor review removed hardcoded internal signal names from the measured
eight-bit reader path; an additional real `u_core.data_in` port check reads
`00000000` and `10100011` from shared IDs `#3–#10` at the two timestamps.
The shared port IDs (`#1–#18`) are retained as an alias clue only. No source
alias is derived from them or from equal values.

| Source-bound field | GHW path | Selected IDs | 5,000 ps | 15,000 ps |
| --- | --- | --- | --- | --- |
| `internal_word` | `/processorci_top/u_core/internal_word` | `#19–#26` | `00000000` | `10100011` |
| `words(0)` | `/processorci_top/u_core/words` | `#27–#34` | `00000000` | `10100011` |
| `words(1)` | `/processorci_top/u_core/words` | `#35–#42` | `01010101` | `01011100` |
| `sentinel` | `/processorci_top/u_core/sentinel` | `#43–#50` | `UUUUUUUU` | `UUUUUUUU` |

All 8/8 values match the accepted same-run live checkpoint. The sentinel's
known mask is `00000000`; only `0` and `1` are known. At both requested times,
`select_observation` selects the waveform candidate for a
`settled-at-timestamp` request. With GHW alone, a `ReadOnly` request is
unresolved because the candidate has a different phase.

## Bounds and negative outcomes

The adapter rehashes the actual source and trace bytes before conversion,
then hashes both output byte streams against caller pins. Maximum sizes are
4,096 bytes for each input, 8,192 hierarchy output bytes, 16,384 timed output
bytes and 1,000,000 converter bytes. Each converter call has a five-second
timeout and a file-size resource cap. Size, timeout, conversion and hash
failures yield explicit unresolved reasons.

Focused in-memory negative listings reject absent or conflicting resolution,
missing or duplicate hierarchy paths, wrong array range, width, bit order or
IDs, missing or repeated selected values, malformed logic states, duplicate
requested-time sections and truncated output. The saved GHW has two time-zero
sections; a time-zero query therefore returns `duplicate_requested_time`.
A truly absent path returns `missing_path`, and an absent requested tick or
selected value returns `missing_time` or `missing_value`. Synthetic negatives
are parser checks, not observed backend defects. The parser uses an exact
requested section; it never substitutes a previous section or zero.

The focused command was:

```sh
PYTHONDONTWRITEBYTECODE=1 python -m pytest -q tests/test_ghw_observation_reader.py tests/test_observation_contract.py
```

The worker run passed **58 tests**. After supervisor path/capture guards,
the focused reader and contract rerun passed **62 tests**. The saved trace
supplies evidence only for these
types, paths, indices and settled timestamps. The installed `ghwdump`
previously omitted a demonstrated same-timestamp delta transient, so this
adapter does not prove delta or `ReadOnly` equivalence. General alias mapping,
NVC behavior, arbitrary GHW types, consumer wiring and a default format
remain open.
