# M2-OBS bounded Ibex live and FST binding capture

**Status:** prepared from accepted source audit `90cf30e` and fixed ledger
`403440c`. This is one real-wrapper evidence checkpoint under the existing
`M2-OBS` gate. It does not change the 21 gate IDs, the accepted GNU body-only
null policy, a production reader, any consumer, or a default trace format.

## Question and immutable inputs

Can one normal Ibex Verilator/Cocotb simulation expose the source-selected
32-bit `ibex_top.Processor.instr_addr_o` at the exact live path
`processorci_top.Processor.instr_addr_o` after Cocotb `ReadOnly`, and can a
same-run FST independently identify that port by a unique declaration path,
range and ID at the sampled physical times? The reviewed wrapper directly
associates that port with `processorci_top.core_addr`; equal values alone do
not establish a trace alias or waveform `ReadOnly` phase.

Preflight and record these exact bytes before building:

| Input | Required pin |
| --- | --- |
| Published `RV-Bench/config/cores/ibex.json` | SHA-256 `4bd90ca5fcb2b824fa41ce89616d113f8dcf261daa4e0c873edca06c55b12216` |
| `RV-Bench/cores/ibex` checkout | HEAD `19592a1fc7ba7e85427906cd4d86b8356b91a45d`, selected tracked files clean |
| `cores/ibex/rtl/ibex_top.sv` | SHA-256 `4ac2430fa4467bf9be66afc90465240c216f36d0158ec6d0f7064bb36d9a200e` |
| `wrappers/ibex.sv` | SHA-256 `ea5b567ae37fd6c74164b33161fdfcfe47992c5de89c4e2d610151b23ae7e88b` |
| Tracked neutral projection `tests/fixtures/m2_ibex_neutral.json` | SHA-256 `e60a60bb8ba866a51b4be58fb2487d972ddabbf4cbcea75278ec3380096f7cf3` before the one trace-format flag is added in scratch |
| `/usr/bin/verilator` 5.054 | SHA-256 `d74a5f9cbe9665135fcdcfe2415894e26951d98eb5f01621c38955e6845003d9` |
| `/usr/bin/fst2vcd` | SHA-256 `727e1d46c9e0163a2e9fe393dfaab5b73f13915d98d433ffbfc3456ba678c622` |
| Cocotb | 2.1.0 from `/tmp/hdl4b-cocotb-2.1`; check both `cocotb-config` and Python at execution |

The authored checkout currently has an untracked `obj_dir/`; it is outside
the eight selected inputs. Record it in preflight, do not read it as source,
and build only in the isolated scratch directory.

The tracked projection carries the **eight ordered** `sim_files` from the
published config, five include directories, top `ibex_top`, source revision,
`PIPELINED_WISHBONE`, and Verilator language `1800-2023`. The exact previously
accepted normal-route compile argv is printed in
[`hdl4b_pinned_evaluation.md`](../hdl/hdl4b_pinned_evaluation.md), including
`-DSIMULATION`, `-DPIPELINED_WISHBONE`, `--vpi`, `--public-flat-rw`,
`--trace`, `--trace-structs`, `--trace-underscore`, the eight ordered core
files, bridges and wrapper. Generate a fresh neutral Makefile through
`load_inspector_inputs` and `create_neutral_cocotb_makefile`; in a **scratch
copy** of the pinned projection add exactly one schema-supported
`--trace-fst` compile flag. Compare effective selected source order, defines,
include paths and these visibility flags with the accepted argv, allowing
only scratch paths, the Cocotb test module and that one format flag to differ.
Record the complete actual compile argv and Makefile hash. Stop on a changed
source role, missing/extra define or flag, wrong top or wrong wrapper.

## Worker ownership and one-run acceptance

- Own only new `tests/test_m2_ibex_live_fst_binding.py`, a compact attributed
  `tests/fixtures/m2_ibex_binding_excerpt.json`, and
  `docs/m2_ibex_live_fst_binding_checkpoint.md`. The neutral input fixture
  above is already tracked and must remain byte-identical. Do not edit
  production code, existing tests, source checkouts, ledger or checklist.
- Use one isolated scratch build and **at most one** serial Verilator compile
  plus one short Cocotb run. Invoke the generated Makefile's `regression`
  target with `SIM_ARGS=--trace`, `COCOTB_HDL_TIMEUNIT=1ns`,
  `COCOTB_HDL_TIMEPRECISION=1ps`, an explicit XML path, `make -j1`, and the
  isolated Cocotb PATH. Cap the combined command at 120 seconds. The normal
  accepted Ibex route completed in about 19 seconds; do not broaden to a
  202-key collection or rerun after a pin/visibility failure. Record the
  exact make argv, frontend argv, versions, stdout/stderr, XML, exit code,
  source/config/wrapper/test/Makefile hashes and raw FST size/SHA-256.
  Retain the raw log, XML, FST and converted VCD in the isolated local scratch
  root through supervisor review; the committed excerpt must attribute its
  selected declaration, ID, time events and live rows to those exact hashes.
  Do not add an unbounded trace binary to Git.
- Drive only bounded reset/clock and inert bus inputs. At two explicit
  checkpoints (prefer 5,000 and 15,000 ps, or report why these cannot be
  reached), `await ReadOnly()` in the Cocotb case, then record simulator
  time, top and `Processor` instance paths, the exact
  `Processor.instr_addr_o` handle `_path`, declared 32-bit width/range,
  `core_addr` handle path/width, bits and known mask. Require one passing XML
  case and an attributed structured log record for each checkpoint. Reject
  missing or duplicate instance, renamed/flattened handle, wrong path,
  index, width or time; do not substitute the top output for a missing
  internal handle. Live bits must be valid 32-bit values. Compare wrapper
  and internal bits but do not infer alias identity from equality.
- Convert the **actual** same-run FST at most once with the pinned
  `fst2vcd`, under a bounded timeout and output-size limit. Record raw FST
  and converted VCD hashes independently; do not demand a historical FST
  hash because `$date` metadata may vary. Parse complete VCD declarations
  and timescale for the selected 32-bit port. Require exactly one selected
  declaration path, explicit `[31:0]` range and a nonempty unique selected
  ID, with unambiguous last-known event at each physical checkpoint. Check
  physical time by the declared unit and compare the decoded settled bits
  and known mask with the separately attributed live records. Missing path,
  reused selected ID, conflicting range, ambiguous same-time events or
  unknown time unit yield an **unsupported** binding result. Keep live
  `ReadOnly` and waveform `settled-at-timestamp` as separate phase labels.
- After decoding, run source-only mutation controls for changed config/core
  or wrapper pin; changed `.instr_addr_o(core_addr)` association; absent or
  duplicate `Processor`; wrong live path, width, index, time or phase; wrong
  or duplicate selected FST ID/range; altered event and changed trace hash.
  Each must reject binding admission without another build, run or FST
  conversion. Existing focused observation tests may run without simulation.

## Disposition boundary and resources

If all source, live and trace identity pins pass, report **one fixture-specific
Ibex source/live/settled-waveform binding** with the exact run artifacts. A
failed assertion or unavailable internal path is an explicit unsupported
outcome, not a reason to widen the experiment or mark the source verified.
Do not set `source_verified=True` before the post-run independent trace and
source checks; do not wire this binding into a production consumer. Matching
settled values do not prove waveform delta/`ReadOnly` equivalence, a general
generated-wrapper mapper, backend alias rules, unknown-state support, or a
default FST/GHW choice. `M2-OBS` remains **Open**.

This worker needs the **exclusive simulator slot** for one Verilator build
and one Cocotb run. No GHDL/NVC build, second format, real-core suite or
collection pass is authorized. Stop and report the first concrete failure
when the cap or a preflight pin is exceeded. The supervisor reviews the
checkpoint and updates the fixed ledger separately.
