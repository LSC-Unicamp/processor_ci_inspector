# HDL-3C distributed-bank audit: F03x register-bank discovery boundary

Date: 2026-12-10. Scope: one READ-ONLY bounded analysis of why the generic
`regfile_finder` discovery pipeline returned zero register-file candidates for
the pinned F03x core even though a GHDL VPI/GPI traversal found 32 readable
32-bit TMR register cells. This document owns no production change, runs no
simulator, adds no mandatory gate, and produces no broad CSV. It owns only
`docs/hdl3c_distributed_bank_audit.md` on branch
`gabcro/inspector-distributed-bank-audit` (based on accepted `3ac654e`).

All handle observations are GHDL **VPI/GPI** observations through Cocotb 2.1.0
(`libcocotbvpi_ghdl.so`). Literal VHPI was unavailable in this toolchain and is
not claimed anywhere below (accepted checkpoint:
`docs/f03x_stimulus_vhpi_checkpoint.md`, lines 3 and 26).

## Inputs and pins

- Accepted checkpoint: `docs/f03x_stimulus_vhpi_checkpoint.md` (stimulus and
  GHDL handle results; register-bank visibility section, lines 24-28).
- Saved stimulus artifacts:
  `/tmp/f03x-stimulus-vhpi-attempt/test_f03x_stimulus_vhpi0/{generic,qualified}.json`
  and `f03x_stimulus_probe.py` in the same directory.
- Saved normal-run artifacts:
  `/tmp/f03x-normal-v12-attempt/test_f03x_normal_v12_one_attem0/output/F03x/{F03x_reg_file.json,F03x_labels.json,F03x_analysis_progress.json}`,
  `cli_stdout.log`, and `F03x.json` in the attempt root.
- Discovery pipeline source (read-only): `src/regfile_finder.py` at
  `3ac654e`, 3,639 lines.
- Pinned F03x RTL (read-only, prepared tree of the saved normal attempt):
  `prepared/F03x/klessydra-f0-3th/*.vhd`, source revision
  `c8d82f8b97530aabd5bd11cbb5dc4f0a9dee8a81` (`F03x_labels.json` lines 5-9).

## Read-only commands used for this audit

```sh
git log --oneline -3 && git status --short
grep -n "def \|class " src/regfile_finder.py
sed -n '250,345p' prepared/F03x/klessydra-f0-3th/RTL-Processing_Pipeline_TMR.vhd
sed -n '281,334p' prepared/F03x/klessydra-f0-3th/CMP-TMR_REG.vhd
grep -n "regfile" prepared/F03x/klessydra-f0-3th/{PKG_RiscV_Klessydra.vhd,PKG_RiscV_Klessydra_thread_parameters.vhd,STR-Klessydra_top.vhd}
python3 -c "import json; ...print visibility keys/counters..."   # generic.json/qualified.json
grep -n "Failed to find a handle at index" cli_stdout.log | wc -l
grep -o "index [0-9]*" cli_stdout.log | awk '{print $2}' | sort -n | uniq -c
grep -n "Visibility summary\|no visible candidates" cli_stdout.log
```

No file outside `docs/hdl3c_distributed_bank_audit.md` was created or modified.

## 1. Observed evidence (artifacts, not inference)

### 1.1 Normal run: zero candidates

`output/F03x/F03x_reg_file.json` (compact form, `src/regfile_finder.py:2916`):

- `"regfile_candidates": []`, `"selected_regfile": null`,
  `"selected_regfile_interface": {"status": "rejected_interface", ...}`.
- `output/F03x/F03x_labels.json`: `"analysis_state": "partial"`, reason
  "No visible register-file candidate was found"; GHDL 6.0.0 (Dunoon);
  elaboration `-gPIPELINED_WISHBONE=true`; source revision
  `c8d82f8b97530aabd5bd11cbb5dc4f0a9dee8a81` (`F03x.json`, attempt root).
- `output/F03x/F03x_analysis_progress.json` shows discovery reached the
  confirmation stage with nothing to confirm; no simulator run was performed
  for this audit (read-only constraint).
- `cli_stdout.log` line 30: `#Looking for the register file - regfile_finder.py #`;
  12,348 `WARNING gpi Failed to find a handle at index N` lines, indices
  0..31 dominating (802 occurrences each for 20..31). All occur between log
  lines 33 and 12380, i.e. inside the register-file finder phase.
  **Interpretation (evidence, not proof):** these are GPI lookup failures for
  32 distinct object indices during candidate probing, consistent with the
  finder attempting per-word index probes that the GHDL GPI backend cannot
  resolve for the F03x hierarchy. They are *not* attributed to a specific
  candidate here because no candidate list exists to attribute them to.

### 1.2 Stimulus run: what the traversal actually saw

`/tmp/f03x-stimulus-vhpi-attempt/test_f03x_stimulus_vhpi0/generic.json`
(qualified.json identical for the visibility section):

- `visibility`: `{visited: 1604, search_limited: false, found: 1115,
  expected: {"regfile": [], "regfile_int": [], "regfile_wire": []}}`.
- 32 `GPI_MODULE` handles named `tmr_cmp_regfile0..31`, all direct children
  of `processorci_top.u_processor.pipe`, class `HierarchyObject`, each with
  exactly 9 children (32x9 = 288 non-module entries of `found`).
- Per-cell children (readable at reset in both generic and qualified modes):
  - `tmr_reg_i_en`, `tmr_reg_i_clk`, `tmr_reg_i_sync_rst_n`,
    `tmr_reg_i_async_rst_n`: `GPI_LOGIC`, readable.
  - `tmr_reg_i_data`, `tmr_reg_o_data`, `tmr_reg_o_int_data_a/b/c`:
    `GPI_LOGIC_ARRAY`, type `Range(31,'downto',0)`, readable, value 0 at reset.
- The probe (`f03x_stimulus_probe.py`) is a bounded BFS (3000-object budget,
  depth cap 12) whose `found` filter is substring `regfile*` or
  (`tmr` and (`reg`|`cell`)); its `expected` filter is exact-name match.
  Zero hits for the three expected names is therefore a filter result, not a
  traversal-scope result: other same-scope signals (e.g. `tmr_reg_ie_en`)
  *were* enumerated, so `list(obj)` on `pipe` returns non-regfile children.

### 1.3 Pinned RTL declarations (read-only, exact lines)

All under `prepared/F03x/klessydra-f0-3th/`:

- `PKG_RiscV_Klessydra_thread_parameters.vhd:8,13,14`:
  `THREAD_POOL_SIZE = 3`, `HARC_SIZE = THREAD_POOL_SIZE`,
  `subtype harc_range is integer range THREAD_POOL_SIZE-1 downto 0`.
- `PKG_RiscV_Klessydra.vhd:13`:
  `type regfile_behavioral_array is array (31 downto 0) of std_logic_vector(31 downto 0);`
  `:22`: `type regfile_replicated_array is array (harc_range) of regfile_behavioral_array;`
- `RTL-Processing_Pipeline_TMR.vhd:17` entity `Pipeline`;
  `:58` port `regfile : out regfile_replicated_array`;
  `:285` `signal regfile_wire : regfile_behavioral_array;` and
  `:286` (adjacent) `signal regfile_int : regfile_replicated_array;`;
  `:295` `regfile <= regfile_int;`.
- `RTL-Processing_Pipeline_TMR.vhd:332` commented-out
  `Replicated_TMR_reg_file_gen : for h in 0 to 1 generate` and `:682`
  commented-out `end generate`; `:335..670` 32 *direct* instances
  `TMR_CMP_regfile0..31 : TMR_REG_rst_0`, generic `DataWidth => 32`, each with
  `tmr_reg_i_en => WB_stage_en`, `tmr_reg_i_clk => clk_i`,
  `tmr_reg_i_data => regfile_wire(N)`, `tmr_reg_i_sync_rst_n => '1'`,
  `tmr_reg_i_async_rst_n => rst_ni`, `tmr_reg_o_data => regfile_int(0)(N)`
  (e.g. `:335-344` for N=0, `:670-679` for N=31).
- `RTL-Processing_Pipeline_TMR.vhd:2744-2757` combinational process
  `fsm_WB_async`: `regfile_wire <= regfile(0)` default; on reset all entries
  cleared; write only when `instr_rvalid_WB='1' and WB_RD_EN='1' and
  harc_WB=0` → `WB_stage_en<='1'` and
  `regfile_wire(rd(instr_word_WB)) <= WB_RD`.
- `STR-Klessydra_top.vhd:112` signal `regfile`, `:514` instance `Pipe : Pipeline`,
  connections at `:491,:555`.
- `CMP-TMR_REG.vhd:281-293` entity `TMR_REG_rst_0` (port list as instantiated);
  `:295` architecture `TMRr0`; `:297-299` storage signals
  `tmr_reg_o_int_data_A/B/C`; `:312` clocked process `tmr_reg_update`
  (async rst loads zeros; on `rising_edge(tmr_reg_i_clk)` with
  `tmr_reg_i_en` writes `tmr_reg_i_data`); `:331-333` combinational process
  `tmr_reg_voter` driving `tmr_reg_o_data` as majority-of-three of A/B/C.

**Key structural fact:** the 32 instances are per-word storage cells of ONE
logical 32x32 bank (`regfile_int(0)(N)` for N=0..31, single shared write
enable, single write-data bus `regfile_wire`). They are *not* 32 independent
architectural register files. The RTL declares 32-element arrays
(`regfile_int` and `regfile_wire`), but neither was visible in the saved
GHDL VPI/GPI traversal, so the finder had no visible array to classify as
one bank.

## 2. Why zero candidates: code-boundary trace

Discovery entry: `discover_regfile_array_candidates`
(`src/regfile_finder.py:876`). Hierarchy children are descended and **never**
entered into `scope_leaves` (`:920-931`); only non-hierarchy (flat signal)
handles become scope leaves (`:940-945`). Early stop at score >= 100 (`:963`).

### 2.1 The 32 module handles can never be grouped

`tmr_cmp_regfile0..31` are `HierarchyObject` (evidence 1.2). The traversal
descends into each and never records them as leaves; there is **no rule in
`regfile_finder.py` that gathers N sibling instance handles into one
distributed bank candidate**. This is a structural absence, not a
misclassification: no code path in the file (checked all classification
branches: `_classify_array_like_candidate:358`, `_classify_flat_vector_candidate:496`,
`_classify_vector_group:610`, `_classify_scalar_bit_clusters:660`,
flattened-hart rule `:422-446`, bit-sliced rule `:448-478`) takes a list of
sibling hierarchy handles as input. Even if they were leaves, they carry no
width (`GPI_MODULE`), so they fail every leaf classification gate.

### 2.2 Per-cell shape rejection (each `tmr_cmp_regfileN` subtree)

Inside a cell, the 32-bit children are `GPI_LOGIC_ARRAY`
`Range(31 downto 0)` (evidence 1.2). In `_classify_array_like_candidate`
the Case-1 gate requires `handle_type in ARRAY_TYPES or "ARRAY" in handle_type
or "MEMORY"` (`:373`); sampling children of a 32-bit packed vector yields
1-bit elements, so `storage_word_width = 1` and `word_width = None`
(`:484-487` flat-vector fallback when `storage_word_width in (None, 1)`).
Then:

- depth-32 branch (`:398`) needs a 32-element array of 32-bit words; the
  cell has one 32-bit word, depth 1 → fail.
- flattened-hart-bank rule (`:422-446`) needs `depth % 32 == 0 and
  2 <= depth//32 <= 8` → `32//32 = 1` → fail.
- bit-sliced rule (`:448-478`) needs ≥ 2 logical registers from
  `_parse_reg_bit_indices` (`:567`) → the cell exposes one 32-bit vector
  name (`tmr_reg_o_data`), not 32 bit-named registers → `logical_registers = 1` → fail.
- flat-vector fallback (`_classify_flat_vector_candidate:496`) requires
  `width % word_width == 0` and depth in `REGFILE_DEPTHS = {16,31,32}`
  (`:31-32`); depth = 1 ∉ {16,31,32} → `None` (`:512-517`).

Cell scalars (`tmr_reg_i_en/clk/...`, width 1) match neither
`_parse_trailing_index` (`:550`) nor `_parse_reg_bit_indices` (`:567`) name
patterns, so no vector-group or scalar-bit-cluster candidate is produced
(`_classify_vector_group:610` requires leaf width in
`REGFILE_WORD_WIDTHS = {32,64}` (`:621`) and contiguous indices (`:636`);
`_classify_scalar_bit_clusters:660` requires ≥ 2 bit-named registers).

**Conclusion (evidence-based):** the zero-candidate result is determined at
code level: per-cell shapes are rejected by every branch, and no branch
aggregates the 32 sibling cells into one bank. The normal-run log's 12,348
GPI index-lookup failures (indices 0..31, 802× each for 20..31) are consistent
with the finder's per-word probing of arrays whose element handles the GHDL
GPI backend cannot resolve, but the finder emitted no candidate list, so
attribution stays at the level of "probing failed during candidate scoring",
not "candidate X failed at step Y".

## 3. Missing observation and bounded discriminating check

**Not determinable from saved artifacts:** why the exact-name handles
`regfile`, `regfile_int`, `regfile_wire` are absent from the traversal even
though the probe enumerated other same-scope signals. Two hypotheses, both
unproven:

- H1: GHDL's VPI/GPI layer does not expose these composite/array-typed
  signals/ports at all (or exposes them under a different class/name), so
  `list(obj)` on `pipe` never yields them.
- H2: the probe's `expected` filter (exact-name match) is too strict for the
  actually-exposed name (e.g. prefixed or aliased), while `found` (substring)
  also missed them because they do not contain `regfile*`/`tmr`+`reg` in the
  exposed form — but note `regfile` *does* contain `regfile`, so if it were
  exposed with any `regfile`-containing name it would have been in `found`;
  this weakens H2 and favors H1, yet remains a hypothesis.

**Bounded discriminating check (no simulator run in this task):** a
GHDL-only enumeration of `processorci_top.u_processor.pipe` children via
`ghdl -i/-m` + a minimal VPI `list(obj)`/`value(obj)` dump of immediate
`pipe` children with class + type strings (no name filtering; at most 256
children, with truncation reported), comparing against the
`found` set. If `regfile*` appears with any name/class, H2 is confirmed and
the fix is a probe-filter widening; if it never appears, H1 is confirmed and
the finding is a GHDL VPI exposure gap for composite signal types, which
would also explain the 802×-each `Failed to find a handle at index 20..31`
warnings if the finder probes those signals by index. This check is out of
scope for this task (no simulator runs allowed) and is recorded as the next
bounded step, not executed.

## 4. Invariants for a possible generic distributed-bank preservation rule

A future rule (not proposed as mandatory here) that would *preserve* a
distributed bank would need to hold ALL of the following invariants; any
violation must reduce the bank to non-register status or an unknown status:

1. **Word count**: exactly 32 addressable words (the architectural
   register-file size), not a subset and not a multiple-of-32 group of
   something else. The rule must not assume every group of 32 siblings is a
   bank.
2. **Uniform width**: every word is exactly 32 bits (`REGFILE_WORD_WIDTHS`
   membership), with identical directionality and no mixed-width words.
3. **Contiguity/coverage**: the 32 words cover indices 0..31 with no gaps
   and no duplicates; a 31-word bank with one missing index is a *different*
   object (see decoy D1).
4. **Single write domain**: one shared write-enable and one write-data bus
   index the same word set (as `WB_stage_en`/`regfile_wire(N)` do here); a
   bank whose words have per-word independent write enables is not a
   register file but a register *collection*.
5. **Clock/write semantics**: each word is written on a clock edge (not
   purely combinationally) and, for RISC-V, index 0 reads as hardwired zero
   while remaining writable in the write domain (x0 must not be enforced as
   a storage requirement, only as a read behavior — the current code has no
   x0 handling and this invariant documents the gap).
6. **Path stability**: word paths are stable across the elaboration (no
   hierarchy that changes with generics); the rule must record the
   elaboration-time paths it bound to.
7. **Readability vs writability separation**: a word's *readable* output
   being visible does not make it the storage element; the rule must bind to
   the clocked-storage object (here `tmr_reg_o_int_data_A/B/C` written by
   `tmr_reg_update`, `CMP-TMR_REG.vhd:312`), not to a combinational output
   (here `tmr_reg_o_data`, voted, `:331-333`). Readability alone (the
   checkpoint doc's warning) is insufficient.
8. **Non-register lookalikes rejected**: generate-array counter banks,
   combinational alias banks, partially-written banks, and banks of
   non-word-sized objects must not classify as register files (see §5).

## 5. Synthetic acceptance fixture (finite, non-F03x-specific)

One fixture, specified here; not created, not run, not F03x-specific. It is
a cocotb-style synthetic DUT with a *distributed bank* built the F03x way
(N sibling instance cells, one shared write enable, one write bus) plus five
negative decoys. The fixture is the acceptance contract for a hypothetical
generic distributed-bank rule; until such a rule exists and passes this
fixture, no preservation claim is made.

### 5.1 Positive control: `bank32_good`

- Entity `bank32_good`: 32 instances `cell0..cell31` of a word cell
  (generic `W=32`), each with ports `i_en`, `i_clk`, `i_data[31:0]`,
  `i_rst_n`, `o_data[31:0]`; internal storage signals `s_int_a/b/c` written
  by a clocked process on `rising_edge(i_clk)` when `i_en='1'`,
  `o_data` combinational majority (or simple pass-through — either is fine;
  the invariant is the clocked storage, not the voter).
- Shared `en` and per-word `data(N)` bus exactly as §4 invariant 4.
- Reset clears all words; index 0 reads back 0 after reset and after a write
  of 0; writes to 1..31 read back their written value.
- **Pass contract**: rule returns exactly one candidate, 32 words × 32 bits,
  contiguous, status "visible/confirmed" after the dynamic check below;
  candidate binds to the storage objects (not `o_data` outputs).
- **Fail contract**: any of — 31 or 33 words; mixed widths; non-contiguous
  indices; per-word independent enables; combinational-only storage;
  binding to `o_data` instead of `s_int_a/b/c`; or a rule that also
  classifies any decoy below.

### 5.2 Negative decoys (all must be rejected by the rule)

- **D1 `bank31_gap`**: 31 cells, index 7 missing. Fails word count +
  contiguity (§4.1, §4.3). Expected: no candidate, or candidate rejected with
  reason "gap".
- **D2 `bank16_bit`**: 32 cells of 16-bit words. Fails uniform width
  (§4.2). Expected: no candidate.
- **D3 `alias_bank`**: 32 *combinational* wires driven by a 32×32
  combinational lookup of one storage array (alias bank, no clocked storage).
  Fails clock/write semantics (§4.5, §4.7). Expected: no candidate —
  readability must not suffice.
- **D4 `partial_write_bank`**: 32 cells but only cells 0..15 have a write
  enable; 16..31 are read-only mirrors of 0..15. Fails single write domain /
  coverage (§4.3, §4.4). Expected: no candidate.
- **D5 `counter_bank`**: a generate array of 32 instances that is *not* a
  register file (e.g. a bank of 32 32-bit counters with increment, or an
  ECC-coded counter bank). Fails write-domain semantics and
  non-register-lookalike rejection (§4.4, §4.8). Expected: no candidate.

### 5.3 Dynamic confirmation requirement

Before any classification result is *preserved* (i.e. before a candidate is
recorded as an architectural register file), the fixture contract requires a
dynamic confirmation step: a short write/read program over indices 0..31 that
observes (a) reset-zero readback, (b) write-then-read round trip for ≥ 8
indices including index 0 and index 31, (c) no-write stability (a word not
written stays stable across ≥ 4 clocks). A candidate that passes only the
static shape checks but fails dynamic confirmation must be reported as
"shape-matched, unconfirmed", never as confirmed. This mirrors the existing
confirmation gate (`_confirm_classification_results:1923`, thresholds 70/75;
`run_regfile_program_and_trace:1767` traces only `visibility_status ==
"visible"` handles, `:1792-1794`).

## 6. Residual HDL-3C limits (unchanged by this audit)

- GHDL VPI/GPI exposure gaps: composite/array-typed signal visibility is not
  established (§3); the 802×-each index-lookup failures suggest index-based
  probing fails for at least one array-shaped object family.
- VHPI is unavailable in this toolchain; all statements are VPI/GPI
  (`docs/f03x_stimulus_vhpi_checkpoint.md:3,26`).
- No simulator was run for this audit; all findings are from saved artifacts
  and read-only source/RTL inspection.
- The finder's early-stop at score ≥ 100 (`:963`) and 3000-object/depth-12
  probe budget (`f03x_stimulus_probe.py`) mean absence-of-candidate can also
  be budget-driven in other designs; this audit's conclusion is about the
  F03x shape, not a universal guarantee.
- No new mandatory gate, no Wrapper/RV-Bench/upstream change, no ledger or
  checklist edit, no broad CSV was produced by this task; the only owned
  file is this document.
