# M2-OBS Ibex live and FST binding checkpoint

**Disposition:** one fixture-specific source/live/settled-waveform binding was admitted. `M2-OBS` remains **Open**. The capture does not establish waveform delta and Cocotb `ReadOnly` phase equivalence, general wrapper mapping, backend alias behavior, unknown-state handling, or a default trace format.

The complete attributed excerpt is [`tests/fixtures/m2_ibex_binding_excerpt.json`](../tests/fixtures/m2_ibex_binding_excerpt.json). The one-run artifacts remain under `/tmp/m2-ibex-live-fst-49977827/` for supervisor review: `stdout.log`, `stderr.log`, `cocotb.xml`, `frontend_argv.jsonl`, `live.jsonl`, `dump.fst`, `dump.vcd`, `Makefile`, and the scratch `ibex.json`. `run_test_source.py` retains the test source at execution before the post-run parser and mutation controls were added. The excerpt records hashes and sizes, the complete actual compile argv, and the exact make argv.

## Source and build identity

Preflight matched the published Ibex config SHA-256 `4bd90ca5...`, core top `4ac2430f...`, wrapper `ea5b567a...`, tracked neutral projection `e60a60bb...`, Verilator binary `d74a5f9c...`, and `fst2vcd` binary `727e1d46...`. The Ibex checkout HEAD was `19592a1fc7ba7e85427906cd4d86b8356b91a45d`; its selected tracked files were clean. Its untracked `obj_dir/` was excluded from source selection and build. Both `cocotb-config` and the execution Python reported Cocotb 2.1.0 from `/tmp/hdl4b-cocotb-2.1`; Verilator reported 5.054.

The scratch copy added only `--trace-fst` to the pinned projection. `load_inspector_inputs` and `create_neutral_cocotb_makefile` produced Makefile SHA-256 `5eeaab07ab367a1af17f608eda47fdf34d1a74c51c3bec9f60b0f7248994ca2b`. The generated selected source order, five includes, `-DSIMULATION`, `-DPIPELINED_WISHBONE`, top `processorci_top`, final wrapper `wrappers/ibex.sv`, and `--vpi --public-flat-rw --trace --trace-structs --trace-underscore` matched the accepted argv in [`hdl4b_pinned_evaluation.md`](hdl4b_pinned_evaluation.md). The captured compile argv confirms these roles and the one added format flag.

The single `make -j1` regression used `SIM_ARGS=--trace`, time unit `1ns`, precision `1ps`, and explicit `cocotb.xml`; it finished in 18.897 seconds with exit 0. XML reports exactly one test and zero failures or errors. No second build or run was made.

## Live and waveform observations

At both 5,000 and 15,000 ps, after `await ReadOnly()`, Cocotb resolved exactly one `processorci_top.Processor`. Its `instr_addr_o` handle had exact path `processorci_top.Processor.instr_addr_o`, 32-bit width, and `[31:0]` range. The wrapper `processorci_top.core_addr` handle also had width 32. Both live values were `00000000000000000000000010000000` with all bits known. The test drove only clock, reset and inert bus inputs. The wrapper source directly associates `.instr_addr_o(core_addr)`; equality is recorded as a value comparison only.

The actual FST is 30,497 bytes, SHA-256 `a39e8157de8c8535e6992b9304f0c5ef6d5d1f593cdc7745a6495788fdccb5b2`. One bounded conversion by the pinned `/usr/bin/fst2vcd` produced a 186,216-byte VCD, SHA-256 `824ac4489feed7881bb8c3d64d264c3269b596dcdc4fc7a3fde163ea0aadae53`. The complete VCD has 3,302 declarations and a `1ps` timescale. Exactly one declaration has the selected path, width 32 and explicit `[31:0]` range; its ID `J#` occurs in no other declaration. Its last event before each checkpoint occurred at 0 ps, carried the same 32 known bits, and remained settled through the VCD's 15,000 ps endpoint. The waveform comparison is labeled `settled-at-timestamp`, separately from the live `ReadOnly` label.

The source-only controls rejected changed config/core or wrapper hashes, altered port association, absent or duplicate `Processor`, wrong live path/width/index/time/phase, invalid or reused selected trace ID, conflicting range, altered event bits, and changed trace hash. The focused test passed without another simulator invocation or FST conversion. `source_verified=True` in the excerpt was assigned only after the independent source, live, XML, declaration, event and hash checks passed; no production reader or consumer was changed.
