# Static HDL checkpoints

## HDL 1A source-role acceptance

The frozen HDL 1A source-role criterion is supported by the existing neutral
input, HDL discovery and normal-workflow fixtures. `tests/test_neutral_input.py`
checks dictionary-form simulation entries, library metadata, selected order,
duplicate authored paths, and the distinction between absent and explicitly
empty original source lists. `tests/test_hdl_discovery.py` checks direct RTL,
generated RTL with distinct authored and simulation languages, missing
authored sources, duplicate analysis evidence, and separate original versus
simulation output roles. `tests/test_neutral_workflow.py` checks that a missing
prepared generated RTL file retains the authored SpinalHDL evidence and marks
the simulation input failure explicitly. Source selection and configuration
contents are unchanged; analysis deduplication does not reorder compilation.

```sh
PYTHONDONTWRITEBYTECODE=1 python -m pytest -q \
  tests/test_neutral_input.py tests/test_hdl_discovery.py tests/test_neutral_workflow.py
# 26 passed in 3.24s on the integrated branch after HDL 2A/3B review
```

This accepts the original bounded HDL 1A criterion using existing fixtures;
no source code or pinned static report changed, so no 202-row CSV comparison
or simulator run applies to this acceptance record.

## Direct RTL and normal workflow

`src/hdl_discovery.py` identifies the original HDL for a resolved direct-RTL
job only when exactly one selected source declares the configured top. It
recognizes Verilog/SystemVerilog modules and VHDL entities, honors neutral
language overrides, masks comments and strings, and retains an unresolved
result for absent or duplicate top declarations. The normal neutral workflow
preserves static evidence through preparation and simulation failures. See
the [neutral input checkpoint](../input/neutral_input_checkpoint.md) for the normal
Ibex run.

The static-only command saves a compact HDL and License report without invoking
a simulator or overwriting an existing report:

```sh
python scripts/inspect_static.py \
  --config /path/to/neutral-core.json \
  --source-root /path/to/prepared-checkout \
  --source-revision REVISION \
  --frontend verilator --frontend-version VERSION \
  --reports-dir /path/to/static-results
python scripts/compare_reference_csv.py \
  --reports-dir /path/to/static-results --configs CORE_KEY
```

On the pinned published ibex v1.0 document and source revision
`19592a1fc7ba7e85427906cd4d86b8356b91a45d`, the detector found
`ibex_top` in `rtl/ibex_top.sv` and reported `SystemVerilog`. The 202-row CSV
evaluator reported **one HDL match, zero discrepancies, four unavailable
reviewed fields and seven unreviewed new fields** for this single static-only
report. The later combined static and normal workflow reports are recorded
in the [License checkpoint](../license/license_discovery_checkpoint.md) and the
[neutral input checkpoint](../input/neutral_input_checkpoint.md).

## HDL 2A top declaration acceptance

From accepted `5d91e16` on `gabcro/inspector-hdl2a-fixtures`, the original
frozen `HDL-2A` gate was completed against the HDL plan §6: synthetic
declaration fixtures covering multiline/parameterized modules, VHDL entities,
comments/strings, instantiations, case, duplicate definitions and missing
tops, with a large dependency or wrapper not replacing the actual processor
top. The audit found no parser counterexample, so `src/hdl_discovery.py` is
unchanged; only two focused fixtures were added to the existing declaration
tests in `tests/test_hdl_discovery.py`.

Audit of the pre-existing fixtures against §6:

| §6 criterion | Existing coverage |
| --- | --- |
| Parameterized module declaration | `test_top_declaration_beats_larger_dependency_and_comment_decoys` (`module cpu #(parameter WIDTH=32) ()`) |
| Comments and strings | same test: a `//` line comment, a `/* */` block comment and a `"module cpu"` string decoy; `test_vhdl_entity_case_and_language_override` adds a `--` VHDL comment decoy |
| VHDL entity case | `test_vhdl_entity_case_and_language_override`: `entity CPU is` matches configured top `cpu` case-insensitively |
| Duplicate and missing declarations | `test_ambiguous_or_missing_top_remains_unresolved`: two `module cpu` declarations remain `top_ambiguous`; a missing top remains `top_absent` |
| Large dependency not replacing the top | `test_top_declaration_beats_larger_dependency_and_comment_decoys` (200-wire dependency) and `test_direct_top_is_stable_across_dependency_size_count_and_order` (dependency size, count and source order changes leave the main HDL unchanged) |

The two added fixtures close the genuinely uncovered items without
duplicating existing tests:

- `test_multiline_parameterized_top_with_instantiation_decoys`: a declaration
  whose parameter and port lists span multiple lines is the sole declaration,
  while an earlier-listed `wrap.v` contains only the parameterized
  instantiation `cpu #(.WIDTH(8)) u_cpu (.clk(clk));` inside another module.
  Outcome: `main_hdl` `SystemVerilog`, `hdl_status` `detected`,
  `generated_rtl` false, evidence path `top.sv`. The instantiation is not
  treated as a declaration.
- `test_vhdl_wrapper_instantiation_does_not_replace_core_entity`: a 50-signal
  `processorci_top` wrapper that declares a `cpu` component and instantiates
  it precedes the two-line `entity cpu is` core in source order. The wrapper
  text is GHDL 6.0.0 `--std=08` analysis-syntax clean (a fixture syntax
  check only; no simulation). Outcome: `main_hdl` `VHDL`, `detected`,
  `generated_rtl` false, evidence path `core.vhd`. The wrapper entity, the
  component declaration and the instantiation do not create ambiguity and do
  not replace the top.

Focused verification:

```sh
python -m pytest -q tests/test_hdl_discovery.py
# 18 passed in 0.11s: 16 prior declaration/role/CLI tests plus the two additions
```

Source behavior is unchanged, so `tests/test_neutral_input.py` was not
rerun, and no pinned static report changed, so the 202-row evaluator does
not apply.

Direct parser probes, kept out of the committed fixtures to avoid
duplication, additionally confirmed: exact-identifier matching rejects the
`cpu_helper` prefix name; Verilog case sensitivity holds (`module CPU` does
not match top `cpu`); VHDL package and architecture declarations carrying the
top name do not match; `module automatic cpu` is recognized; a module name
split from `module` across lines is recognized; duplicate multiline
declarations remain `top_ambiguous`; and casefolded VHDL duplicates
(`entity CPU is` plus `entity cpu is`) remain `top_ambiguous`.

Limits for this path remain as previously recorded: escaped direct-RTL
identifiers, preprocessing/conditional-compilation aware top selection, VHDL
extended identifiers, library/mode based disambiguation and broader HDL
aggregation are separate work. The lightweight inspection masks comments and
strings, never silently selects the first textual match, and resolves the
configured upstream top rather than the standardized `processorci_top`
wrapper unless that is genuinely the configured top.

## HDL 2B original framework recognition

Inspector now inspects only the configured authored files for original
framework evidence. It recognizes Chisel and SpinalHDL from Scala imports or
qualified symbols used in hardware definitions. It parses Python ASTs for
supported imports and hardware constructs, and recognizes Bluespec dialects
through source syntax. Ordinary Scala and Python, intermediate files and
unavailable evidence leave the original HDL unresolved. Multiple supported
frameworks remain ambiguous. Analysis deduplicates authored paths and
emits evidence paths in lexical order because source ordering does not affect
framework identity. The original and simulation lists in the effective job
retain their configured order.

`generated_rtl` describes the implementation route supported by the config
or the authored framework evidence. `simulation_hdls` describes the expected
languages of the selected simulation paths, including unavailable paths.
The normal report's `simulation` state and reason record whether those paths
were available and simulation could run.

The test corpus covers Chisel, SpinalHDL, both Bluespec dialects, Amaranth,
nMigen, Migen, MyHDL, PyRTL and PyMTL3. The recognizers are bounded lexical
and AST checks. Framework analysis reads at most 512 candidate files,
4 MiB per file and 64 MiB in total. Full language and scope resolution,
arbitrary framework constructs and externally supplied generation-entry disambiguation remain
outside this gate. License evidence from original generator sources remains
an open License gate. Escaped direct-RTL identifiers, preprocessing-aware
top selection and broader HDL aggregation are separate work.

### Pinned comparison

Four temporary neutral v1.1 documents projected the checkout folder,
repository, configured top, ordered files, authored sources and include
directories from RV-Bench revision
`bc479527debe00bee704f16a86b2ae739114adad`. Each document used the corresponding
checkout HEAD as its source pin. All the configured authored files were
tracked at those pins. The prepared VexRiscv Verilog already existed locally
with SHA-256 `465818cbe2ff15dce9fc73f1508b9513eb5eefdaa8700ed75757ca7001167b8f`.

| Config | Checkout revision | Main HDL | Simulation HDLs | Present simulation sources |
| --- | --- | --- | --- | --- |
| VexRiscv | `2130484fe93c04edc0f17a4991108fdef9db89b3` | SpinalHDL | Verilog | 1/1 |
| flute_minimal | `9b2b056527429e509c719c417a588b3ea594949b` | Bluespec | Verilog | 17/29 |
| minerva | `6109879ea78c7f026ef42dc8ad7ae7780ab95ca1` | Python (Amaranth) | Verilog | 0/1 |
| sodor_1stage | `e5638c39e5750ea98527547fbc3f9d269c451f3a` | Scala (Chisel) | Verilog, SystemVerilog | 1/2 |

```sh
python src/main.py --input-format neutral --frontend verilator -b \
  -d /path/to/RV-Bench/cores -c /path/to/neutral-fixtures \
  -t /path/to/empty-wrapper-directory -o /path/to/reports
python scripts/compare_reference_csv.py --reports-dir /path/to/reports \
  --configs VexRiscv flute_minimal minerva sodor_1stage
```

The normal CLI used Verilator 5.054 for frontend identification. VexRiscv
stopped at wrapper selection in this static gate and the other three runs
stopped at missing simulation files. The static-only command also completed
for VexRiscv. The first unavailable simulation files were
`src_Core/CPU/mkCPU.v` for Flute, `minerva_cpu.v` for Minerva, and `Top.v`
for Sodor. These reports contain static classification evidence.

The baseline at `316bb5d` had four license matches and four unavailable HDL
fields. This checkpoint reports eight matches (four HDL and four license),
zero discrepancies, twelve unavailable dynamic fields and twenty-eight
unreviewed fields. Coverage is four reports in the 202-row reference.

## HDL 2C LOC retirement and source roles

The neutral classifier uses configured `source_files` for authored original
HDL and the resolved, ordered simulation files for `simulation_hdls`. A direct
RTL configuration, including one with an empty `source_files` list, requires
exactly one declaration of the configured top. A generated RTL configuration
requires recognized framework evidence in authored sources; generated Verilog
or SystemVerilog cannot supply that original label. `other_hdls` records the
other recognized original languages separately from `simulation_hdls`.
Missing or competing evidence has a deterministic unresolved or ambiguous
status. Neither file size nor dependency order selects a main HDL.

The legacy flat-config CLI still uses `identify_language`. With a configured
`top_module`, a direct RTL config applies the same declaration check. A legacy
generated config uses its configured simulation RTL files to select the
simulator language: Verilog/SystemVerilog mixes route to SystemVerilog with a
warning, while missing or incompatible files return `Unknown` with a warning.
This routing label does not change neutral original HDL classification. For
older direct configs without a top, the CLI retains a single-language label
only when every configured source exists and has that same recognized RTL
language. This compatibility fallback does not use LOC. Source order,
per-file VHDL libraries, flags, generics and frontend argv remain owned by
the existing compilation path.

Focused verification: `python -m pytest -q tests/test_hdl_discovery.py
tests/test_native_vhdl_makefile.py -k 'not generated_native_makefile_runs_cocotb'`
passed 26 tests with one simulator smoke test deselected. A bounded static
comparison used pinned VexRiscv, flute_minimal, minerva, sodor_1stage and Ibex
configurations and source checkouts. VexRiscv and Ibex used `inspect_static.py`;
the other three used `characterize_static` fallback because selected generated
simulation files were absent. The 202-row CSV evaluator, limited to these five
keys, reported five partial configurations, **10 matches, zero discrepancies,
15 unavailable reviewed fields and 35 unreviewed fields**. Those are static
classification results, not simulation or waveform success.

## HDL 3A ordered native GHDL prerequisite

On `gabcro/inspector-orca-parallel`, commits `c97623a` and `ab8f4b9`
carry the neutral GHDL multi-library build increment. The resolved
`rtl_files` order now drives one actual `ghdl -a` invocation per source,
with its configured VHDL library, before Cocotb imports the native
`processorci_top` wrapper, elaborates, and runs. The selected frontend
executable and `--std`/stage flags reach those commands. This replaces
Cocotb's per-library variable grouping, which does not preserve order
when libraries interleave.

The controlled `tests/test_neutral_makefile.py` run passed 8/8 under pinned
Cocotb 2.1.0 and installed Cocotb 2.0.1 with GHDL 6.0.0. Its fixture has
`support`, `aux`, `support`, `aux`, then `work` source dependencies; captured
frontend argv showed that exact analysis sequence, followed by wrapper
import, elaboration and simulation. The existing work-library smoke and
invalid-library/mismatched-wrapper checks also passed. `nvc` is unavailable
on this host, so NVC execution is unverified.

This is a native build and order checkpoint, not the full HDL 3A gate:
the fixture does not exercise processor clock/reset or memory communication,
and no pinned real VHDL processor was simulated. No 202-row CSV comparison
applies to this synthetic fixture; the static HDL matches above remain
separate from simulation and waveform evidence.

### Native clock/reset and instruction fetch observation

Commit `8a94b21` adds a separate neutral v1.1 VHDL fixture with four selected
sources in interleaved `support`, `aux`, `support`, `work` libraries and a native
`processorci_top` wrapper. Under GHDL 6.0.0 and pinned Cocotb 2.1.0, Cocotb
drove the wrapper clock, held and released reset, and answered two instruction
fetch requests. It asserted the request, address, PC, returned instruction and
fetch-completion signals. Captured frontend argv showed the four ordered
`-a` analyses with selected libraries and flags, then wrapper `-i`, top `-m`
and simulation `-r`. A missing native wrapper failed before Makefile creation.

The bounded command below passed 4/4 tests in 1.40 seconds in the pinned
Cocotb environment. It is native simulation evidence for a synthetic fixture.
No waveform was captured and no reference CSV field applies. A pinned real
VHDL processor and NVC execution remain unverified.

```sh
PATH=/tmp/inspector-hdl3a-cocotb-210/bin:$PATH \
  /tmp/inspector-hdl3a-cocotb-210/bin/python -m pytest \
  tests/test_neutral_ghdl_observation.py \
  tests/test_neutral_makefile.py::test_ghdl_receives_work_sources_in_contract_order \
  tests/test_neutral_makefile.py::test_named_vhdl_libraries_and_mismatched_wrapper_fail_closed -v
```

### HDL 3A real-core GHDL preflight: riscv-hls

At RV-Bench `bc479527debe00bee704f16a86b2ae739114adad`, the legacy
`config/cores/riscv-hls.json` selects the prepared core checkout
`c2d40eb8ff6899b70f81cbb67690039c932a2c42` and top `cpu_step`. A temporary
`core-config/v1` 1.1.0 document projected its three files **in their configured
order**: `cpu_step_csr.vhd`, `cpu_step.vhd`, then `write_reg.vhd`, all in `work`.
It projected `--std=08 -fsynopsys -frelaxed` exactly. The existing overlay
`overlay/riscv-hls/wrappers/riscv-hls.vhd` declares `processorci_top`, instantiates
`cpu_step`, and exposes `sys_clk`, active-low `rst_n`, and the `core_*` bus.
No source or wrapper was modified.

One bounded native attempt used `/usr/bin/ghdl` 6.0.0, Cocotb 2.1.0, and:

```sh
PATH=/tmp/inspector-hdl3a-cocotb-210/bin:$PATH \
  /tmp/inspector-hdl3a-cocotb-210/bin/python /tmp/inspector_hls_preflight.py
# Script's exact simulator command:
make -f /tmp/inspector-hdl3a-realcore-ip6xn100/Makefile regression \
  COCOTB_RESULTS_FILE=/tmp/inspector-hdl3a-realcore-ip6xn100/cocotb.xml
```

The temporary script, projected document, Makefile, Cocotb probe, XML, and full
log are under `/tmp/inspector-hdl3a-realcore-ip6xn100/`, except the script at
`/tmp/inspector_hls_preflight.py`. The generated Makefile invoked these analysis
commands, in order, followed by wrapper import, elaboration, and simulation:

```sh
/usr/bin/ghdl -a --std=08 -fsynopsys -frelaxed --workdir=sim_build -Psim_build --work=work /home/gabcro/Code/Processor_CI/RV-Bench/cores/riscv-hls/riscv-core/vivado/nexys4-ddr/nexys4-ddr.srcs/sources_1/bd/toplevel/ipshared/f547/hdl/vhdl/cpu_step_csr.vhd
/usr/bin/ghdl -a --std=08 -fsynopsys -frelaxed --workdir=sim_build -Psim_build --work=work /home/gabcro/Code/Processor_CI/RV-Bench/cores/riscv-hls/riscv-core/vivado/nexys4-ddr/nexys4-ddr.srcs/sources_1/bd/toplevel/ipshared/f547/hdl/vhdl/cpu_step.vhd
/usr/bin/ghdl -a --std=08 -fsynopsys -frelaxed --workdir=sim_build -Psim_build --work=work /home/gabcro/Code/Processor_CI/RV-Bench/cores/riscv-hls/riscv-core/vivado/nexys4-ddr/nexys4-ddr.srcs/sources_1/bd/toplevel/ipshared/f547/hdl/vhdl/write_reg.vhd
/usr/bin/ghdl -i --std=08 -fsynopsys -frelaxed --workdir=sim_build --work=work /tmp/inspector-hdl3a-realcore-ip6xn100/wrappers/riscv-hls.vhd
/usr/bin/ghdl -m --std=08 -fsynopsys -frelaxed --workdir=sim_build -Psim_build --work=work processorci_top
/usr/bin/ghdl -r --std=08 -fsynopsys -frelaxed --time-resolution=ps --workdir=sim_build -Psim_build --work=work processorci_top --vpi=/tmp/inspector-hdl3a-cocotb-210/lib/python3.13/site-packages/cocotb/libs/libcocotbvpi_ghdl.so
```

**Disposition: native compile and elaboration succeeded; bus observation is
partial.** GHDL emitted a shared-variable warning and startup metavalue
warnings. The first probe held reset for four rising edges, released it,
observed `core_cyc=1`, `core_stb=1`, `core_we=0`, `core_sel=15`, and
`core_addr=0`, then drove read data `0x00000013` and `core_ack=1`. At 50 ns,
`core_cyc` was `0`, contrary to the probe's asserted `1`. That assertion was
premature: a request may deassert after being serviced. The first XML recorded
one `AssertionError` failure; Make exited 2. This is a probe expectation
failure, not evidence of a simulator defect.

Wrapper inspection limits the handshake interpretation: `core_ack_mux` is
assigned from `core_ack` in its pipelined and passthrough branches, but is
never read by the core or bus control logic. The wrapper captures
`core_data_in_mux` whenever a read chip-enable is active. Therefore the
observed deassertion cannot be attributed to acknowledgment, and the first
probe did not establish a completed handshake or instruction execution.

A second and final bounded native attempt used the same pinned projection,
GHDL 6.0.0, Cocotb 2.1.0, and a probe changed to expect `core_cyc=0` and
`core_stb=0` after the response, lower `core_ack` at the next falling edge,
and search up to 80 cycles for a fetch at address 4 after NOP `0x00000013`:

```sh
PATH=/tmp/inspector-hdl3a-cocotb-210/bin:$PATH \
  /tmp/inspector-hdl3a-cocotb-210/bin/python /tmp/inspector_hls_preflight_corrected.py
# Exact simulator command:
make -f /tmp/inspector-hdl3a-realcore-n3607xxb/Makefile regression \
  COCOTB_RESULTS_FILE=/tmp/inspector-hdl3a-realcore-n3607xxb/cocotb.xml
```

Its three ordered `ghdl -a` invocations and wrapper `-i`, `-m`, and `-r`
completed as before. At 50 ns, the probe failed while formatting its
post-response diagnostic: `int(dut.core_addr.value)` raised `ValueError:
Can't convert LogicArray to int: it contains non-0/1 values`. Its XML records
`tests=1`, `failures=1`, `errors=0`, `sim_time_stop=50.0` ns, with failure type
`ValueError`; Make exited 2. The diagnostic converted `core_cyc` and
`core_stb` before the address, but emitted no values, so this run does not
independently assert their deassertion. It never lowered ACK or reached the
next-fetch search. The unresolved address after the first request is a
partial observation, not a diagnosed simulator or core defect. The corrected
probe, XML, and full log are in `/tmp/inspector-hdl3a-realcore-n3607xxb/`;
the launcher is `/tmp/inspector_hls_preflight_corrected.py`. The 120-second
bound did not expire in either attempt. No third real-core run was made.

`tests/test_neutral_ghdl_realcore.py` checks the pin-derived neutral projection
and wrapper selection without running another simulator. NVC remains unavailable
on this host and has no execution result. No 202-row CSV comparison applies:
no pinned report field changed.

### HDL 3A pinned riscv-hls CE-qualified native observation

On `gabcro/inspector-hdl3a-hls-ce` based on `cd9d638`, one further bounded
native run used RV-Bench `bc479527debe00bee704f16a86b2ae739114adad`,
prepared riscv-hls `c2d40eb8ff6899b70f81cbb67690039c932a2c42`, the
unchanged `overlay/riscv-hls/wrappers/riscv-hls.vhd`, GHDL 6.0.0 and Cocotb
2.1.0. The selected files remained `cpu_step_csr.vhd`, `cpu_step.vhd`,
`write_reg.vhd` in that order, all in `work`, with
`--std=08 -fsynopsys -frelaxed`. The repeatable focused probe is
`tests/test_neutral_ghdl_hls_ce.py`. The run command was:

```sh
PATH=/tmp/inspector-hdl3a-cocotb-210/bin:$PATH \
  /tmp/inspector-hdl3a-cocotb-210/bin/python -m pytest -q \
  tests/test_neutral_ghdl_hls_ce.py \
  --basetemp=/tmp/inspector-hdl3a-hls-ce-attempt
```

The test launched exactly one `make -f
/tmp/inspector-hdl3a-hls-ce-attempt/test_pinned_hls_ce_native_obse0/Makefile
regression
COCOTB_RESULTS_FILE=/tmp/inspector-hdl3a-hls-ce-attempt/test_pinned_hls_ce_native_obse0/cocotb.xml`
with a 120-second subprocess timeout. Captured frontend argv, in order (the log has the same arguments and an extra
space after the flags from Make expansion):

```sh
/usr/bin/ghdl -a --std=08 -fsynopsys -frelaxed --workdir=sim_build -Psim_build --work=work /home/gabcro/Code/Processor_CI/RV-Bench/cores/riscv-hls/riscv-core/vivado/nexys4-ddr/nexys4-ddr.srcs/sources_1/bd/toplevel/ipshared/f547/hdl/vhdl/cpu_step_csr.vhd
/usr/bin/ghdl -a --std=08 -fsynopsys -frelaxed --workdir=sim_build -Psim_build --work=work /home/gabcro/Code/Processor_CI/RV-Bench/cores/riscv-hls/riscv-core/vivado/nexys4-ddr/nexys4-ddr.srcs/sources_1/bd/toplevel/ipshared/f547/hdl/vhdl/cpu_step.vhd
/usr/bin/ghdl -a --std=08 -fsynopsys -frelaxed --workdir=sim_build -Psim_build --work=work /home/gabcro/Code/Processor_CI/RV-Bench/cores/riscv-hls/riscv-core/vivado/nexys4-ddr/nexys4-ddr.srcs/sources_1/bd/toplevel/ipshared/f547/hdl/vhdl/write_reg.vhd
/usr/bin/ghdl -i --std=08 -fsynopsys -frelaxed --workdir=sim_build --work=work /tmp/inspector-hdl3a-hls-ce-attempt/test_pinned_hls_ce_native_obse0/wrappers/riscv-hls.vhd
/usr/bin/ghdl -m --std=08 -fsynopsys -frelaxed --workdir=sim_build -Psim_build --work=work processorci_top
/usr/bin/ghdl -r --std=08 -fsynopsys -frelaxed --time-resolution=ps --workdir=sim_build -Psim_build --work=work processorci_top --vpi=/tmp/inspector-hdl3a-cocotb-210/lib/python3.13/site-packages/cocotb/libs/libcocotbvpi_ghdl.so
```

The probe drove clock and active-low reset for four rising edges, then held
`core_ack=0` throughout. It sampled `core_addr`, `core_we` and `core_sel` only
when the wrapper's byte-lane request CE (`core_cyc`, equal to `core_stb`) was
asserted. It supplied NOP read data `0x00000013` before the next rising edge;
the wrapper captures enabled reads at that edge and retains the data when CE
falls. At **40 ns**, the probe recorded `CE_REQUEST cycle=0
addr=0x00000000 we=0 sel=0xf ack=0`. At **50 ns**, it recorded
`CE_DEASSERTED cycle=1 ack=0` and ended without sampling inactive address.
No subsequent request was sought after that bounded deassertion observation.

Pytest passed 1/1 in 0.71 seconds. Cocotb XML at
`/tmp/inspector-hdl3a-hls-ce-attempt/test_pinned_hls_ce_native_obse0/cocotb.xml`
reported `tests=1`, `failures=0`, `errors=0`, `skipped=0`, and
`sim_time_stop=50.0 ns`; the full frontend and probe log is the sibling
`attempt.log`. This establishes one ACK-independent **CE read request and its
deassertion** on the custom synchronous HLS byte-lane memory interface. It
does not establish instruction execution, a completed bus transaction,
Wishbone response behavior, or an ISA pass. GHDL still emitted startup
metavalue warnings, and no NVC run or waveform was made. No reference CSV
applies to this probe-only evidence.

### HDL 3A pinned ORCA native preflight

On `gabcro/inspector-hdl3a-orca` based on `c1f1b15`, one bounded run used
RV-Bench `bc479527debe00bee704f16a86b2ae739114adad`, prepared ORCA
`0117900aefe71c1faf6d55d4d791b49a21aa32db`, the unchanged
`overlay/ORCA/wrappers/ORCA.vhd`, `/usr/bin/ghdl` 6.0.0, and Cocotb 2.1.0.
The temporary `core-config/v1` 1.1.0 projection retained all 23 configured
sources in order, assigned every source to `work`, selected top `orca`, and
passed `--std=08 -frelaxed -Wno-hide`. The wrapper maps `rst_n` through an
inverter to core reset and maps its `core_*` instruction and `data_mem_*` data
ports to the core's Wishbone ports. Its default `PIPELINED_WISHBONE=false`
uses direct ACK and read-data passthrough. No source or wrapper was changed.

```sh
RUN_PINNED_ORCA_GHDL=1 PATH=/tmp/inspector-hdl3a-cocotb-210/bin:$PATH \
  /tmp/inspector-hdl3a-cocotb-210/bin/python -m pytest -q \
  tests/test_neutral_ghdl_orca.py \
  --basetemp=/tmp/inspector-hdl3a-orca-attempt
```

This pinned real-core test skips in default pytest runs. Setting
`RUN_PINNED_ORCA_GHDL=1` explicitly opts in; the original request assertion
remains active and the documented run currently fails after 80 clocks without
a known active instruction request.

The test invoked one `make -f
/tmp/inspector-hdl3a-orca-attempt/test_pinned_orca_native_prefli0/Makefile
regression
COCOTB_RESULTS_FILE=/tmp/inspector-hdl3a-orca-attempt/test_pinned_orca_native_prefli0/cocotb.xml`
with a 120-second subprocess timeout. The full actual frontend argv is in
the sibling `attempt.log`. Each of the following source basenames was passed
as `/home/gabcro/Code/Processor_CI/RV-Bench/cores/ORCA/ip/orca/hdl/NAME`
to `/usr/bin/ghdl -a --std=08 -frelaxed -Wno-hide --workdir=sim_build
-Psim_build --work=work`, in this observed order:

```text
utils.vhd constants_pkg.vhd components.vhd register_file.vhd alu.vhd
branch_unit.vhd load_store_unit.vhd sys_call.vhd vcp_handler.vhd
instruction_fetch.vhd decode.vhd execute.vhd orca_core.vhd
bram_sdp_write_first.vhd oimm_throttler.vhd oimm_register.vhd cache.vhd
cache_controller.vhd a4l_master.vhd axi_master.vhd cache_mux.vhd
memory_interface.vhd orca.vhd
```

The remaining actual frontend argv (Make printed an extra space after the
flags) was:

```sh
/usr/bin/ghdl -i --std=08 -frelaxed -Wno-hide --workdir=sim_build --work=work /tmp/inspector-hdl3a-orca-attempt/test_pinned_orca_native_prefli0/wrappers/ORCA.vhd
/usr/bin/ghdl -m --std=08 -frelaxed -Wno-hide --workdir=sim_build -Psim_build --work=work processorci_top
/usr/bin/ghdl -r --std=08 -frelaxed -Wno-hide --time-resolution=ps --workdir=sim_build -Psim_build --work=work processorci_top --vpi=/tmp/inspector-hdl3a-cocotb-210/lib/python3.13/site-packages/cocotb/libs/libcocotbvpi_ghdl.so
```

**Disposition: compile and elaboration passed; the bounded native request
observation failed.** Cocotb reached the wrapper and held `rst_n=0` through
four rising edges. At 30 ns, `core_cyc=0` and `core_stb=0` were known; at
35 ns it drove `rst_n=1`. With `core_ack=0`, `core_data_in=0x00000013`,
`data_mem_ack=0`, and `data_mem_data_in=0`, the probe found no cycle where
both instruction `core_cyc` and `core_stb` were known high during the next
80 rising edges. It sampled no inactive address. At 830 ns its assertion
`no known active instruction request in 80 cycles` failed; Make exited 2.
The actual Cocotb XML reports `tests=1`, `failures=1`, `errors=0`,
`skipped=0`, `sim_time_stop=830.0 ns`, and failure type `AssertionError`.
GHDL emitted startup `numeric_std` metavalue warnings. This evidence does
not identify whether the absent request is caused by the core, wrapper
defaults, or the probe's bounded stimulus. No instruction transaction,
execution, ISA result, or characterization is established. NVC was not
available and was not run. No pinned report field changed, so no 202-row
CSV comparison applies.

### HDL 3A selected VHDL generic routing

On `gabcro/inspector-hdl3a-generics` from freeze `20c99bd`, the neutral GHDL
Makefile now projects selected `design.vhdl_generics` as `-gNAME=VALUE` run
arguments. Cocotb 2.1.0's `Makefile.ghdl` puts `GHDL_RUN_ARGS` before the top
unit and `SIM_ARGS` after the top and VPI option. GHDL 6.0.0 accepts the
override in that latter position. The generated Makefile appends the generic
arguments to caller `SIM_ARGS`, preserving run options such as `--wave`.
Inspector requires a wrapper generic and
an explicit same-name `generic map` association to the resolved core. A
missing association, duplicate selected name ignoring case, or multiple core
instances fails before Makefile creation. Verilog parameters, generator inputs,
other frontends, and incompatible wrappers remain rejected.

Validation used `/usr/bin/ghdl` 6.0.0, pinned Cocotb 2.1.0, and GNU Make
4.4.1. The synthetic core's `WIDTH` default was 4; the neutral selection was
`WIDTH=9`. The wrapper declared `WIDTH`, forwarded `WIDTH => WIDTH`, and
exposed the core's 8-bit width value. Cocotb observed 9 at 1 ns. The selected
frontend was an executable shim that recorded argv and executed `/usr/bin/ghdl`.
The exact commands were:

```sh
PATH=/tmp/inspector-hdl3a-cocotb-210/bin:$PATH \
  /tmp/inspector-hdl3a-cocotb-210/bin/python -m pytest -q \
  tests/test_neutral_ghdl_generics.py --basetemp=/tmp/inspector-hdl3a-generic-review
# 2 passed in 0.72s after the SIM_ARGS preservation correction,
# including one bounded native GHDL/Cocotb run
PATH=/tmp/inspector-hdl3a-cocotb-210/bin:$PATH \
  /tmp/inspector-hdl3a-cocotb-210/bin/python -m pytest -q tests/test_neutral_makefile.py
# 8 passed in 12.23s
PATH=/tmp/inspector-hdl3a-cocotb-210/bin:$PATH \
  /tmp/inspector-hdl3a-cocotb-210/bin/python -m pytest -q \
  tests/test_neutral_ghdl_generics.py::test_unforwarded_selected_generic_fails_before_makefile
# 1 passed in 0.04s after the final guard tightening
git diff --check
# passed
```

The native fixture invoked `make -f
/tmp/inspector-hdl3a-generic-review/test_selected_generic_changes_0/Makefile
regression SIM_ARGS=--wave=trace.ghw
COCOTB_RESULTS_FILE=/tmp/inspector-hdl3a-generic-review/test_selected_generic_changes_0/result.xml`
with a 60-second bound. The captured selected frontend argv, in order, was:

```text
--version
-a --std=08 --workdir=sim_build -Psim_build --work=work /tmp/inspector-hdl3a-generic-review/test_selected_generic_changes_0/core.vhd
-i --std=08 --workdir=sim_build --work=work /tmp/inspector-hdl3a-generic-review/test_selected_generic_changes_0/wrappers/sample_wrapper.vhdl
-m --std=08 --workdir=sim_build -Psim_build --work=work processorci_top
-r --std=08 --time-resolution=ps --workdir=sim_build -Psim_build --work=work processorci_top --vpi=/tmp/inspector-hdl3a-cocotb-210/lib/python3.13/site-packages/cocotb/libs/libcocotbvpi_ghdl.so --wave=trace.ghw -gWIDTH=9
```

The XML reported one Cocotb test, zero failures, zero errors, zero skips,
and `sim_time_stop=1.0 ns`; the caller's `--wave` also produced `trace.ghw`.
The negative fixture removed the wrapper's
`generic map`; Inspector raised before writing an output directory. This
demonstrates GHDL generic routing for a direct forwarding wrapper. It does
not validate arbitrary wrapper transformations, NVC (not installed), a pinned
real processor with selected generics, or a reference CSV field. HDL 3A's
GHDL generic gap is resolved for supported wrappers; the broader frozen
criterion remains open for NVC execution.

## HDL 3B conversion removal

From accepted `516f54f`, Inspector's legacy flat-config VHDL route now
requires a native `processorci_top` VHDL wrapper. The audit found conversion
calls in `main.py` and the standalone `simulate.py`, generated Verilog source
references in both legacy Makefile branches, and the conversion-only
protected-identifier repair helper. Those calls, references, and helpers were
removed. A missing native wrapper or unsupported simulator fails before
compilation; the normal legacy path records the failure while retaining
previously valid static labels. The standalone script also rejects VHDL
sources before invoking Verilator. Direct and generated Verilog/SystemVerilog
routes and the legacy Icarus default remain in place.

Native GHDL and NVC source lists, configured libraries and order, and VHDL
flags are unchanged. A selected legacy `rvbench_vhdl_generics` map now reaches
native GHDL through GNU Make's `override SIM_ARGS +=` only when the wrapper
directly declares and forwards each selected generic to the configured core
top; caller run options remain present. An incompatible wrapper
fails explicitly. NVC with selected legacy generics fails explicitly because
that binding was previously implemented only by the deleted conversion path;
NVC execution remains unverified because NVC is unavailable. Neutral GHDL
generic routing and its captured frontend argv are unchanged.

Validation commands:

```sh
PYTHONDONTWRITEBYTECODE=1 PATH=/tmp/inspector-hdl3a-cocotb-210/bin:$PATH \
  /tmp/inspector-hdl3a-cocotb-210/bin/python -m pytest -q \
  tests/test_named_parameters.py tests/test_native_vhdl_makefile.py \
  -k 'missing_native_wrapper_and_unsupported_simulator or vhdl_wrapper_uses_ghdl or library_tagged_sources_and_distinct_wrapper_alias or ubuntu_ghdl_is_selected_without_path_guessing or named_nvc_backend_is_fixed_in_makefile or generated_verilog_uses_legacy_makefile_default or legacy_vhdl_generic_uses_native_ghdl_wrapper or standalone_simulator_rejects_vhdl_without_conversion or verilog_named_top_parameters_select_verilator'
# 9 passed, 7 deselected, 2 subtests passed after supervisor review
PATH=/tmp/inspector-hdl3a-cocotb-210/bin:$PATH python -m pytest -q \
  tests/test_native_vhdl_makefile.py::NativeVhdlMakefileTests::test_generated_native_makefile_runs_cocotb
# 1 passed; bounded real GHDL/Cocotb synthetic smoke
git diff --check
# passed
```

The failure cases made no compiler call or generated Verilog file and kept
the prior VHDL language and bit-width labels. The targeted Verilog checks
cover a direct named-parameter Makefile and a generated Verilog Makefile
using the legacy Icarus default; they do not assert an end-to-end generated
simulation. No pinned static report changed, so the 202-row evaluator was
not run. The GHDL smoke is native simulation evidence for a synthetic
fixture, separate from static classification; no pinned real VHDL processor
or NVC run was made in HDL 3B.

## HDL 1B build routing acceptance

The frozen HDL 1B criterion requires build routing to follow the actual
selected compile inputs, not the main original HDL, with targeted Verilog,
SystemVerilog, generated, VHDL and unresolved routes retaining working
behavior. The audit found no routing bug, so no source changed.
`create_neutral_cocotb_makefile` branches solely on the resolved job's
frontend and writes `override SIM`, `override CMD` and the selected sources
without consulting any original HDL label; legacy `identify_language` routes
generated flat configs by the selected simulation RTL language and returns
`Unknown` for unavailable, empty, or incompatibly mixed generated evidence,
so mixed and unsupported combinations still fail explicitly. Existing
fixtures already cover targeted Verilog and SystemVerilog neutral argv, GHDL
work and named-library order, wrapper position, legacy generated Verilog
Icarus default, and static original-versus-simulation label separation.

Two focused fixtures close the missing route evidence:

- `tests/test_neutral_makefile.py::test_original_hdl_label_does_not_select_neutral_frontend`
  builds a neutral core whose original sources are either a recognized
  SpinalHDL generator (static label `main_hdl` `SpinalHDL`, detected) or an
  unresolved missing generator (static label unresolved with `source_missing`
  evidence). In both cases the selected `core.sv` compile input drives the
  Verilator frontend Makefile and the captured actual argv: top module
  `processorci_top`, the selected source present, and no original generator
  argument at the frontend.
- `tests/test_native_vhdl_makefile.py::NativeVhdlMakefileTests::test_generated_framework_original_routes_by_selected_simulation_rtl`
  builds a legacy generated config whose original source is a SpinalHDL
  Scala generator. `identify_language` follows the selected simulation RTL
  and the generated Makefile keeps the legacy no-flag defaults: Icarus for
  plain Verilog and Verilator for SystemVerilog, with the selected source and
  no reference to the original generator.

Validation commands:

```sh
PYTHONDONTWRITEBYTECODE=1 PATH=/tmp/inspector-hdl3a-cocotb-210/bin:$PATH \
  /tmp/inspector-hdl3a-cocotb-210/bin/python -m pytest -q \
  tests/test_neutral_makefile.py tests/test_native_vhdl_makefile.py \
  tests/test_named_parameters.py
# 27 passed, 4 subtests passed in 45.09s
PYTHONDONTWRITEBYTECODE=1 PATH=/tmp/inspector-hdl3a-cocotb-210/bin:$PATH \
  /tmp/inspector-hdl3a-cocotb-210/bin/python -m pytest -q \
  "tests/test_neutral_makefile.py::test_original_hdl_label_does_not_select_neutral_frontend" \
  "tests/test_native_vhdl_makefile.py::NativeVhdlMakefileTests::test_generated_framework_original_routes_by_selected_simulation_rtl"
# 3 passed, 2 subtests passed in 24.87s
git diff --check
# passed
```

The affected-file run includes the suites' own bounded synthetic simulation
cases: three bounded Verilator/Cocotb neutral runs (one pre-existing plus the
two new routing cases) and three bounded GHDL runs (two pre-existing neutral
work-library runs plus the legacy native smoke). No separate additional
Verilator run was executed. Limits: the fixtures are synthetic routing and
argv evidence, not static CSV comparison or pinned real-processor validation;
the static original label and the simulation language are asserted as
separate roles only. No pinned static report changed, so the 202-row
evaluator was not run. The pinned acceptance venv lacks the optional
`licenseclassifier` dependency, so `tests/test_hdl_discovery.py` cannot be
collected there; the system interpreter collects all 18 of its cases. That
pre-existing environment limit is unrelated to routing and outside this
acceptance's owned scope. The legacy CLI default remains flat pending paired
caller migration. With these routes proven on selected compile inputs, the
frozen HDL 1B gate is met.
