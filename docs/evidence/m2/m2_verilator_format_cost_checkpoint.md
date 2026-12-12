# M2-OBS bounded Verilator FST/VCD format cost checkpoint

This is one local measurement on Inspector descendant `7a5b9cd` of the accepted
`6d943e4` work. Two serial Verilator 5.054 builds and two short Cocotb 2.1.0
runs used byte-identical SystemVerilog core, wrapper, and live Cocotb case
inputs. FST and VCD each passed one Cocotb XML case with zero failures and
errors. The paired run isolates the schema-supported `--trace-fst` compile
option; both invocations passed `SIM_ARGS=--trace` at runtime. It does not
choose a production format. `M2-OBS` remains Open with 21 gate IDs and the
accepted GNU body-only null policy unchanged.

The opt-in full pytest invocation was:

```sh
M2_VERILATOR_FORMAT_COST=1 PYTHONDONTWRITEBYTECODE=1 /tmp/hdl4b-cocotb-2.1/bin/python -m pytest -q -s tests/test_m2_verilator_format_cost.py --basetemp=/tmp/m2-verilator-format-cost-run
```

It completed the **two builds and two runs**, then failed in reader extraction:
the direct Verilator VCD flattens `words[0:1]` under `u_core`, whereas the
converted FST VCD inserts `sv_array words`. The test now normalizes just
those two exact source declarations before applying the existing source-bound
reader subset. A pure replay on the saved traces passed all live, XML,
trace, path, width, index, value, known-mask and metric checks; no additional
build, run or conversion was launched. The focused pure suite passed
**15 tests, 1 opt-in skipped** after that correction. The full end-to-end
pytest has not been rerun after the reader correction to honor the two-build,
two-run limit. The saved-artifact report is
`/tmp/m2-verilator-format-cost-run/test_m2_verilator_format_cost0/checkpoint_replay.json`.

## Pin and workload evidence

Preflight verified these exact files **before building**:

| Tool | Version | SHA-256 |
| --- | --- | --- |
| `/usr/bin/verilator` | 5.054 | `d74a5f9cbe9665135fcdcfe2415894e26951d98eb5f01621c38955e6845003d9` |
| `/usr/bin/time` | GNU Time 1.10 | `ccc576561484fe2c3f83bbceabfeba78408e59ac9c9a8161ad2a017b1037663d` |
| `/usr/bin/fst2vcd` | pinned converter | `727e1d46c9e0163a2e9fe393dfaab5b73f13915d98d433ffbfc3456ba678c622` |

`/tmp/hdl4b-cocotb-2.1/bin/python` and `bin/cocotb-config` both reported
Cocotb `2.1.0`; that environment was first on `PATH`. Each mode had a
separate root and generated, unedited neutral Makefile. Both used
`COCOTB_HDL_TIMEUNIT=1ns`, `COCOTB_HDL_TIMEPRECISION=1ps`, distinct XML files,
and an isolated `PYTHONPATH`. The exact commands, with `<root>` equal to
`/tmp/m2-verilator-format-cost-run/test_m2_verilator_format_cost0/<mode>`,
were:

```text
/usr/bin/time -f '%e %M' -o <root>/scratch/build.time make -j1 -f <root>/scratch/Makefile sim_build/Vtop
/usr/bin/time -f '%e %M' -o <root>/scratch/run.time make -j1 -f <root>/scratch/Makefile regression SIM_ARGS=--trace COCOTB_HDL_TIMEUNIT=1ns COCOTB_HDL_TIMEPRECISION=1ps COCOTB_RESULTS_FILE=<root>/scratch/<mode>.xml
```

Each subprocess had a 90-second cap. The generated FST config held exactly
`tool_options.simulation.flags.verilator=["--trace-fst"]`; the VCD config
omitted `tool_options`. After removing that one key, both configs were equal.
The source and case hashes were equal across roots. The captured compile argv
was equal across roots after replacing the root path and removing the one FST
token. Both compilations included `--vpi`, `--public-flat-rw`, `--trace`,
`--trace-structs`, and `--trace-underscore`. Each frontend log recorded one
`-cc` compile, with no additional compile during `regression`.

| Input or artifact | FST SHA-256 | VCD SHA-256 |
| --- | --- | --- |
| SV core | `c5ae5537ca8eebc339b1058ccc6719a87efe3c02a5c64b3d386e3b2fbd510baf` | same |
| SV wrapper | `942c262e5d7090213f904edc7d6336669886969f3c1b62fb8cd7490a76cdc827` | same |
| Live Cocotb case | `9f404061b4126b0310dea4c00cf29ef7d19ec868d9d74a43c8fa6dada371a841` | same |
| Effective config | `01ca1e33fe490e178f4abb113d472509060f35df8f6185ac89894314c04bdff3` | `51afcd19adec2c8bfc87fa7dcc06ab6449eb1632361a2e8fdc891cae977bfd87` |
| Generated Makefile | `488a4ed60bce49443e010d801232317fb5a05be82673945623a333bde7a8739d` | `943447d1fdf8add322f30d0f808368cb398bc58c135db92ffcc11974136b78e2` |
| Frontend compile argv JSON | `1133e01c3ecbec48cf7995a3a9689bcb4d99b5633bbeec67f1b8b43420e42a58` | `d5caf18d0586c21c253bfc3099e9e7e31c99220f6e4be1ca5f56eda87539e64a` |
| Cocotb XML | `c935f7f066cf88297dc739641a7ef46f092330a98db43b1ef09a15bbfe7810b8` | `32c6b1ff21d37185e936dfc5e46f0781dd880934e5b77e9a82e00ae73d5b875c` |

The report stores the effective frontend compile argv arrays and actual live rows.
The argv hashes above hash compact JSON arrays in their captured argument
order, so root-specific paths make the hashes different by design.

## Measured cost

GNU Time's `%e` is elapsed wall seconds. `%M` is maximum resident size in
KiB for the invoked command's process accounting; it is neither a whole-host
nor a simultaneous process-tree peak. Build and run are separate, serial
measurements. Trace bytes are **final file sizes**, not peak bytes.

| Mode | Build wall | Build max process RSS | Run wall | Run max process RSS | Final trace size |
| --- | ---: | ---: | ---: | ---: | ---: |
| FST | 10.08 s | 402,944 KiB | 0.68 s | 43,264 KiB | 679 bytes |
| VCD | 9.31 s | 400,984 KiB | 0.71 s | 43,388 KiB | 960 bytes |

FST built 0.77 s slower in this pair and produced a trace 281 bytes smaller
than VCD. The run wall difference was 0.03 s and is too small for a general
performance claim from one short run.

| Artifact | SHA-256 |
| --- | --- |
| Same-run FST | `e7754279b97b4cd99bc8654275e33ac60f77d05feedceb4744ca2359cdf76f1f` |
| Direct VCD | `f6c13dc27de730ee8c4d8b46f803874faf1b746224c0a503f865a86f97bb9123` |
| Once-converted FST VCD, 1,077 bytes | `079602c24f4bc339cbcc6c0200aa564bbe62017d8e2330317cd5b0f0b90a7ed7` |

The converter command was `/usr/bin/fst2vcd <fst-root>/scratch/dump.fst`,
once, with a 20-second cap. The converted VCD was only a reader artifact; the
679-byte FST is the final trace size used in the cost table.

## Internal observation comparison

Both live logs had exactly two attributed `M2_VERILATOR_LIVE_JSON` rows at
5,000 and 15,000 ps. Each row asserted the four top ports, `ReadOnly` live
sample time, `processorci_top.u_core` handle, exact internal handle path,
array indices `[0, 1]`, selected index, width 8 and eight actual bits. The
source-defined values and both saved traces agreed on these six selected
settled observations:

| Internal field | 5,000 ps: live / FST / VCD | 15,000 ps: live / FST / VCD | Known masks in both formats |
| --- | --- | --- | --- |
| `internal_word` | `00000000` / `00000000` / `00000000` | `10100011` / `10100011` / `10100011` | `11111111` |
| `words[0]` | `00000000` / `00000000` / `00000000` | `10100011` / `10100011` / `10100011` | `11111111` |
| `words[1]` | `01010101` / `01010101` / `01010101` | `01011100` / `01011100` / `01011100` | `11111111` |

The FST-converted VCD declares the exact paths
`processorci_top.u_core.internal_word` (`-`),
`processorci_top.u_core.words.words[0]` (`.`), and
`processorci_top.u_core.words.words[1]` (`/`). Direct VCD declares
`processorci_top.u_core.internal_word` (`.`),
`processorci_top.u_core.words[0]` (`/`), and
`processorci_top.u_core.words[1]` (`0`). These are independent declaration
and source-shape proofs: both use width 8 and `[7:0]`, and each trace has
three distinct selected IDs. ID letters happen to overlap across formats but
are never treated as cross-format identity. Both readers use `$timescale 1ps`
and reject ambiguous selected events.

Pure negative controls reject missing or duplicated format flags, changed
source or case bytes, missing trace or XML, nonzero XML failures, missing or
malformed elapsed/RSS metrics, wrong live path/index/width/time, selected-event
ambiguity and a changed trace hash. They launched no build or simulation.

This tiny two-state fixture does not measure representative core designs or
other backends. Waveform-only `ReadOnly` and delta-phase equivalence, general
source bindings and alias proof, unknown-state coverage, consumer wiring and
comparable runtime/memory/size evidence on representative workloads remain
unmet master-plan criteria. The measured local tradeoff cannot select a
production default or close `M2-OBS`.
