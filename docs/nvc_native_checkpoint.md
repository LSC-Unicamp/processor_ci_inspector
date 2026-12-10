# Frozen HDL-3A NVC native checkpoint

## Scope and versions

This is one synthetic feasibility run from accepted `b471530`, not neutral
NVC routing acceptance. The host supplied `/usr/bin/nvc` 1.23.1 (LLVM
23.1.5); the pinned environment `/tmp/inspector-hdl3a-cocotb-210` supplied
Cocotb 2.1.0 and its NVC VHPI library. The focused test is opt-in:

```sh
PATH=/tmp/inspector-hdl3a-cocotb-210/bin:$PATH INSPECTOR_RUN_NVC_FIXTURE=1 \
  /tmp/inspector-hdl3a-cocotb-210/bin/python -m pytest -q tests/test_neutral_nvc_observation.py
```

The test resolves the reused GHDL synthetic `core-config/v1` 1.1.0 fixture
with `frontend=nvc`, then writes a temporary Cocotb NVC Makefile. The
selected source and library analysis order captured from the actual NVC
executable was:

| Order | Source | Library |
| --- | --- | --- |
| 1 | `support_pkg.vhd` | `support` |
| 2 | `aux_pkg.vhd` | `aux` |
| 3 | `support_fetch_pkg.vhd` | `support` |
| 4 | `sample_core.vhd` | `work` |
| 5 | `wrappers/hdl3a_wrapper.vhdl` | `work`, after selected files |

Each `-a` received the resolved `--std=2008` and `--relaxed` flags and
`--preserve-case`. The chosen frontend was an argv recorder that executed
`/usr/bin/nvc`; it captured, for example, these command forms (temporary
root abbreviated as `$T`):

```text
nvc --std=2008 --work=support:sim_build/support -L sim_build -a $T/support_pkg.vhd --preserve-case --relaxed
nvc --std=2008 --work=aux:sim_build/aux -L sim_build -a $T/aux_pkg.vhd --preserve-case --relaxed
nvc --std=2008 --work=support:sim_build/support -L sim_build -a $T/support_fetch_pkg.vhd --preserve-case --relaxed
nvc --std=2008 --work=work:sim_build/work -L sim_build -a $T/sample_core.vhd --preserve-case --relaxed
nvc --std=2008 --work=work:sim_build/work -L sim_build -a $T/wrappers/hdl3a_wrapper.vhdl --preserve-case --relaxed
nvc --std=2008 --work=work:sim_build/work -L sim_build -e processorci_top --no-save -gRESET_START=3 -r --load /tmp/inspector-hdl3a-cocotb-210/lib/python3.13/site-packages/cocotb/libs/libcocotbvhpi_nvc.so
```

The make command was `make -j1 -f Makefile regression
COCOTB_RESULTS_FILE=$T/cocotb.xml`, with a 120 second subprocess timeout.
Cocotb's `Makefile.nvc` splits `SIM_ARGS`: `-gRESET_START=3` appeared after
`-e processorci_top` and before `-r`, not in the run arguments. The synthetic
wrapper directly forwards `RESET_START` to `sample_core`; the nondefault
value moved reset PC and the first two request addresses to 3 and 4.
Cocotb XML reported `tests=1`, `failures=0`, `errors=0`, `skipped=0` for
`observe_clock_reset_and_fetch`. Its assertions observed reset holding the
request low, reset release raising it, response words `0xA3` and `0x5C`,
instruction observations, and PC progression to 5.

## Dispositions

- `load_inspector_inputs` resolves the NVC job, preserving selected source
  order, library mapping, flags, and the catalog-selected VHDL generic.
- `create_neutral_cocotb_makefile` currently raises `ValueError: unsupported
  neutral Inspector frontend: nvc` before creating output. The temporary
  projection demonstrates simulator feasibility only; production routing
  remains a gap for the HDL-1B owner after integration. It does not establish
  full HDL-3A or NVC acceptance or change the frozen 21 IDs.
- The temporary projection explicitly requires a native `processorci_top`
  wrapper before writing its Makefile; absence raises `FileNotFoundError`.
  The production neutral NVC route currently rejects the frontend even
  earlier, so it has no wrapper-specific failure yet.
- The test asserts exact selected analysis order from captured argv. An
  out-of-order failure was not run separately under the one-build limit;
  the fixture's package dependencies require the documented order. No
  pinned real core, broad suite, ACT run, or CSV comparison was used.
- The first fixture setup attempted a clock edge at time zero and Cocotb
  failed the reset PC assertion. A one nanosecond settling delay before
  starting the clock fixed that scheduling issue; the single targeted
  retry produced the passing XML above. This is an observation of the
  synthetic fixture, not evidence for other NVC designs.
