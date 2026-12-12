# Bounded M2-OBS FST capture-route checkpoint (neutral `--trace-fst`)

One bounded checkpoint on base Inspector commit `71a46f5` (branch
`gabcro/inspector-m2-fst-route`, 2026-12-12). It closes only the capture
prerequisite gap recorded in `docs/fst_capture_audit.md` and
`docs/fst_reader_contract_audit.md`: the accepted synthetic Verilator/Cocotb
fixture needed a manual scratch Makefile injection because the neutral stage
allowlist `_VERILATOR_STAGE_FLAGS` excluded `--trace-fst`. The owned files are
`src/cocotb_makefile_creator.py`, the new `tests/test_m2_fst_capture_route.py`
and this document. No waveform parser, no M2-OBS closure, no 202-row CSV and
no heavy simulator run are in scope; `src/main.py`, the existing HDL-4A
tests/docs, the ledger and the checklist are unchanged.

## Schema-supported neutral route (determination)

The route exists and needs no cross-tool schema edit:

- `core-config/v1.1.0` `$defs.tool_stage` (in
  `processor_ci_configuration_contracts/schemas/core-config-v1.1.json`)
  defines `flags` as an object whose property names match
  `^[A-Za-z][A-Za-z0-9_-]*$` and whose values are arrays of nonempty strings.
  `tool_options.simulation.flags.verilator = ["--trace-fst"]` is therefore
  schema-valid; no flag-value vocabulary is restricted by the schema.
- The contract resolver (`job.py`, installed from the clean contracts tree at
  `4802dbb`) selects `tool_options.<stage>.flags.<frontend>` verbatim into the
  resolved job's `tool_options.flags` and records it in `provenance` as
  `core.tool_options.simulation.flags.verilator`.
- Master plan §3.4 requires stage-specific compilation inputs (`tool_options`)
  to reach the actual simulation command, and §4 evaluates FST first for
  Verilator traces.

The only blocker was Inspector's own `_neutral_stage_standard` allowlist in
`src/cocotb_makefile_creator.py`. The gap was internal, not a contract gap.

## Bounded change

`src/cocotb_makefile_creator.py` adds the exact token `--trace-fst` to
`_VERILATOR_STAGE_FLAGS` (plus a comment stating that value-carrying or
prefixed variants remain unsupported). Nothing else changed:

- The flag flows schema document → resolved job → validated
  `_neutral_stage_standard` → `COMPILE_ARGS` in the generated neutral
  Makefile. No Makefile is rewritten after generation.
- The neutral trace defaults (`--trace --trace-structs --trace-underscore`)
  are unchanged; `--trace-fst` is opt-in through the selected config.
- The legacy non-neutral `verilator_compile_args` path and the GHDL/NVC
  allowlists are untouched. The existing fail-closed cases
  (`--top-module`, `-GWIDTH=8`, `-f`, `+define+FEATURE=1`) still fail closed.

Runtime contract (installed tools only): Cocotb 2.1.0's
`cocotb/share/lib/verilator/verilator.cpp` harness selects `VerilatedFstC`
when the model is built with `VM_TRACE_FST` and defaults its trace file to
`dump.fst`; runtime `--trace` enables tracing; Cocotb's
`Makefile.verilator` run rule passes `$(SIM_ARGS)` to `sim_build/Vtop`. The
documented invocation therefore passes `SIM_ARGS=--trace` on the `make`
command line (caller-side runtime selection, the same pattern the GHW tests
use with `SIM_ARGS=--wave=trace.ghw`); the generated Makefile itself is never
mutated.

## Environment (pinned pair re-established)

The audit's `/tmp/inspector-hdl3a-cocotb-210` venv was no longer present on
this host, so the pinned pair was rebuilt under `/tmp` before the run:

- `verilator --version` → `Verilator 5.054 2026-11-01 rev v5.054` (`/usr/bin/verilator`).
- `/usr/bin/fst2vcd` (no version option, as recorded in the audits).
- venv `/tmp/inspector-m2-fst-cocotb-210`: Python 3.13.2 (pyenv, matching the
  workspace `.python-version`), `cocotb==2.1.0` from the PyPI wheel
  `cocotb-2.1.0-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.whl`,
  `pytest 9.2.0`, and `processor-ci-configuration-contracts 0.1.0` installed
  non-editable from the clean contracts tree at `4802dbb`
  (`git status --porcelain` empty).

Setup commands:

```sh
pip download cocotb==2.1.0 --no-deps -d /tmp/opencode/cocotb-wheel
python3.13 -m venv /tmp/inspector-m2-fst-cocotb-210
/tmp/inspector-m2-fst-cocotb-210/bin/pip install cocotb==2.1.0 pytest
/tmp/inspector-m2-fst-cocotb-210/bin/pip install \
  /home/gabcro/Code/Processor_CI/processor_ci_configuration_contracts
```

## Fixture

`tests/test_m2_fst_capture_route.py` reuses the accepted synthetic fixture
byte-for-byte: its `CORE`, `WRAPPER` and `OBSERVATION` constants were compared
against `tests/test_fst_capture_audit.py` by extracting the module constants
with `ast` and string-comparing; all three are `True`. The `core-config/v1`
1.1.0 document is the audit document plus

```json
"tool_options": {"simulation": {"flags": {"verilator": ["--trace-fst"]}}}
```

The test never rewrites the generated Makefile; it asserts the projection
contains `--trace-fst` exactly once in `COMPILE_ARGS`, and that the file is
byte-identical before and after the `make` run.

## Exact commands

```sh
cd /home/gabcro/orca/workspaces/processor_ci_inspector/inspector-m2-fst-route

# fail-closed malformed-option fixture (no simulator)
/tmp/inspector-m2-fst-cocotb-210/bin/python -m pytest -q \
  tests/test_m2_fst_capture_route.py::test_malformed_trace_fst_option_fails_closed_before_makefile

# the single small synthetic Verilator 5.054/Cocotb 2.1.0 build
rm -rf /tmp/inspector-m2-fst-route-run
M2_FST_ROUTE=1 PATH=/tmp/inspector-m2-fst-cocotb-210/bin:$PATH \
  /tmp/inspector-m2-fst-cocotb-210/bin/python -m pytest -q \
  tests/test_m2_fst_capture_route.py::test_neutral_trace_fst_route_builds_real_fst \
  --basetemp=/tmp/inspector-m2-fst-route-run

# directly implicated neutral Makefile tests
PATH=/tmp/inspector-m2-fst-cocotb-210/bin:$PATH \
  /tmp/inspector-m2-fst-cocotb-210/bin/python -m pytest -q tests/test_neutral_makefile.py
```

Results: `1 passed in 0.09s`; `1 passed in 10.97s`; `10 passed in 31.39s`.
Inside the route test, the build ran
`make -f <scratch>/Makefile regression SIM_ARGS=--trace
COCOTB_HDL_TIMEUNIT=1ns COCOTB_HDL_TIMEPRECISION=1ps
COCOTB_RESULTS_FILE=<scratch>/cocotb.xml` in `<scratch>` =
`/tmp/inspector-m2-fst-route-run/test_neutral_trace_fst_route_b0/scratch`,
and the reader was `fst2vcd <scratch>/dump.fst` (exit 0, stdout saved to
`<scratch>/dump.vcd`).

## Evidence

Generated Makefile `COMPILE_ARGS` line (neutral projection, unmutated):

```make
COMPILE_ARGS := +1800-2017ext+.sv -Wno-fatal -Wno-lint --trace --trace-structs --trace-underscore -DSIMULATION --trace-fst
```

Exact captured frontend argv (`-cc` entry of `<scratch>/argv.jsonl`, recorded
by an exec-pass-through launcher wrapping `/usr/bin/verilator`):

```sh
-cc --exe -Mdir sim_build --top-module processorci_top +1800-2017ext+.sv \
  -Wno-fatal -Wno-lint --trace --trace-structs --trace-underscore -DSIMULATION \
  --trace-fst --timescale 1ns/1ps --vpi --public-flat-rw --prefix Vtop -o Vtop \
  -LDFLAGS -Wl,-rpath,/tmp/inspector-m2-fst-cocotb-210/lib/python3.13/site-packages/cocotb/libs \
  -L/tmp/inspector-m2-fst-cocotb-210/lib/python3.13/site-packages/cocotb/libs -lcocotbvpi_verilator \
  <tmp>/sample_core.sv <tmp>/wrappers/internal/ahblite_to_wishbone.sv \
  <tmp>/wrappers/internal/axi4lite_to_wishbone.sv <tmp>/wrappers/internal/axi4_to_wishbone.sv \
  <tmp>/wrappers/sample_wrapper.sv \
  /tmp/inspector-m2-fst-cocotb-210/lib/python3.13/site-packages/cocotb/share/lib/verilator/verilator.cpp
```

(`--trace-fst` appears exactly once; the source order is core, the three
bridges, the wrapper, then Cocotb's harness; `run.log` line 3 reports the
`Verilator 5.054 2026-11-01 rev v5.054` banner and line 27 `Initialized
cocotb v2.1.0`.) The run command recorded in `run.log` was
`sim_build/Vtop --trace +MEMORY_HEX=<tmp>/wrappers/internal/memory.hex`,
ending `** TESTS=1 PASS=1 FAIL=0 SKIP=0 ** 15.00`.

Artifact identity (`sha256sum` / `stat` in `<scratch>`):

| Artifact | Size | SHA-256 |
| --- | --- | --- |
| `dump.fst` | 679 bytes | `e3e7452f51f82733049e8a507b01b7ab342f0f3ef3f21e3956608f8b25c43b88` |
| `dump.vcd` | 1,077 bytes | `77451ea7642a7a26e3921a4ec932feef43f76e303c4536f6a8ff312922ba4bbf` |
| `run.log` | 10,151 bytes | `4af817b282e0affca6f365166f43358027e3c0c9d3c533e1d69574d6c456b37f` |
| `cocotb.xml` | 813 bytes | `6ca4fae2abb9596a773ed62c4184aa6eb0f788a6d6cf956d992c0294ba64d2b9` |
| `Makefile` (neutral projection) | 1,661 bytes | `d6328517e2c07b5b515d5499474e9f0e62737a751ad43d91150a367c7706a9ab` |
| `argv.jsonl` | 1,124 bytes | `dcdb5228753866b85fe0462b44604a443bc6ad68990764a3da71a893ef1d39dc` |

The `dump.fst` size matches the audit capture (679 bytes); hashes differ from
the audit because the FST/VCD `$date` strings embed the capture time
(`Sat Dec 12 03:45:10 2026` host local, consistent with `cocotb.xml`
`timestamp="2026-12-12T06:45:10.828579+00:00"`).

Source/array visibility in the converted VCD (exact declared lines):

```vcd
$var logic 8 - internal_word [7:0] $end
$scope sv_array words $end
$var logic 8 . words[0] [7:0] $end
$var logic 8 / words[1] [7:0] $end
```

The top ports `sys_clk/sys_rst/data_in/data_out` are declared in both
`$rootio` and `processorci_top` scopes, as in the reader audit; the test
selects the `processorci_top` scope identifiers.

Two Cocotb `ReadOnly` checkpoint values, live log against the settled FST
values at the aligned timestamps (the test parses both and asserts equality):

| Checkpoint | FST-to-VCD time | `clk rst in out internal word0 word1` |
| --- | --- | --- |
| Reset (`run.log` `CHECK reset`) | `#5000` | `1 1 00000000 00000000 00000000 00000000 01010101` |
| Transition (`run.log` `CHECK transition`) | `#15000` | `1 0 10100011 10100011 10100011 10100011 01011100` |

These are the same seven fields at the same times as the audit and the saved
reader audit, now reached without Makefile mutation. The agreement is of final
settled values at aligned timestamps (`$timescale 1ps`), not phase or
delta-cycle equivalence.

`fst2vcd` result: exit 0; stdout contains `$enddefinitions`, `$timescale`
`1ps` and `$version Generated by VerilatedFst`.

Fail-closed fixture: a document selecting `--trace-fst=1` (value-carrying
variant) raises `ValueError: unsupported neutral verilator simulation flag:
'--trace-fst=1'` before any Makefile or output directory is written
(`tests/test_m2_fst_capture_route.py::test_malformed_trace_fst_option_fails_closed_before_makefile`).

## Limits and what stays open

- One synthetic fixture, two settled-value checkpoints, two-state simulator:
  unknown/`x`/`z` handling is unexercised, alias identity remains a
  source-level fact, and `ReadOnly` phase/delta identity is absent from the
  converted trace. These are unchanged from the reader contract audit.
- Alias/known-mask/delta-phase equivalence, FST/GHW parity, shared reader
  selection and fallback all remain **open**; this checkpoint does not choose
  a format and builds no parser.
- The old audit test `tests/test_fst_capture_audit.py` is unchanged and was
  not re-run (its injection path remains a diagnostic); avoiding another
  simulator run also skipped the 202-row CSV.
- The M2-OBS ledger/checklist lines are untouched by design; this document
  records the route without reopening accepted gates.
- The tracked `src/__pycache__/*.pyc` files churn when the tests import the
  package; their diff was restored to HEAD so the commit contains only the
  three owned files.