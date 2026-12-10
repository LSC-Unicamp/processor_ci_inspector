# Frozen HDL-3A NVC production route checkpoint

## Scope and commands

On branch `gabcro/inspector-hdl3a-nvc-route` from accepted `c7d9c25`, the
neutral Makefile generator now routes resolved Inspector NVC jobs. The host
provided `/usr/bin/nvc` 1.23.1 (LLVM 23.1.5); the pinned environment
`/tmp/inspector-hdl3a-cocotb-210` provided Cocotb 2.1.0 and its NVC VHPI
library. Commands run from this repository:

```sh
/tmp/inspector-hdl3a-cocotb-210/bin/python -m pytest -q tests/test_neutral_nvc_observation.py tests/test_neutral_makefile.py
# 17 passed, 1 skipped in 36.91s (the opt-in native case skipped)
PATH=/tmp/inspector-hdl3a-cocotb-210/bin:$PATH INSPECTOR_RUN_NVC_FIXTURE=1 \
  /tmp/inspector-hdl3a-cocotb-210/bin/python -m pytest -q tests/test_neutral_nvc_observation.py::test_native_nvc_fixture
# 1 passed in 0.78s
```

The native test invokes `make -j1 -f $T/Makefile regression
COCOTB_RESULTS_FILE=$T/cocotb.xml` with a 120-second subprocess timeout.
`$T` below abbreviates the temporary test directory. The generated Makefile
selects an argv-recording executable with `override CMD`; that executable
records the following argv and then executes `/usr/bin/nvc`:

```text
--version
--std=2008 --work=support:sim_build/support -L sim_build -a $T/support_pkg.vhd --preserve-case --relaxed
--std=2008 --work=aux:sim_build/aux -L sim_build -a $T/aux_pkg.vhd --preserve-case --relaxed
--std=2008 --work=support:sim_build/support -L sim_build -a $T/support_fetch_pkg.vhd --preserve-case --relaxed
--std=2008 --work=work:sim_build/work -L sim_build -a $T/sample_core.vhd --preserve-case --relaxed
--std=2008 --work=work:sim_build/work -L sim_build -a $T/wrappers/hdl3a_wrapper.vhdl --preserve-case --relaxed
--std=2008 --work=work:sim_build/work -L sim_build -e processorci_top --no-save -gRESET_START=3 -r --load /tmp/inspector-hdl3a-cocotb-210/lib/python3.13/site-packages/cocotb/libs/libcocotbvhpi_nvc.so
```

The selected four-source support/aux/support/work order is preserved, and
Cocotb's `Makefile.nvc` compiles the wrapper last. `EXTRA_ARGS` carries the
NVC standard through analysis and elaboration. `COMPILE_ARGS` carries
`--relaxed` during analysis. Cocotb splits `SIM_ARGS` so the selected generic
appears after `-e processorci_top` and before `-r`. The test XML reported
`tests=1`, `failures=0`, `errors=0`, `skipped=0` for
`observe_clock_reset_and_fetch`. Assertions covered reset, clock, two fetches
with response words `0xA3` and `0x5C`, and PC progression from the selected
reset value 3 to 5.

## Boundaries

- Missing or incompatible wrapper, invalid generic forwarding, unsupported
  flags, source language, library names, defines, and include directories
  fail before Makefile output. NVC accepts only `--std=1993`, `2000`, `2002`,
  `2008`, or `2019` and the analysis flag `--relaxed`; absent standard defaults
  to `--std=2008`. This intentionally rejects GHDL flag spellings and other
  NVC modes until separately validated.
- The fixture uses a synthetic `core-config/v1` 1.1.0 job. No pinned real
  core, broad suite, 202-row CSV, ACT run, or parallel simulator job was run.
  This evidence does not establish other NVC designs or full HDL-3A
  acceptance. Supervisor review of the production route remains open.
