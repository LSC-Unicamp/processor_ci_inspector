# HDL-4B pinned collection evaluation

Date: 2026-12-12. Scope: the existing frozen HDL-4B gate only. This document
records a flat published-config projection, not a resolved neutral job. The
only collection run is saved in [hdl4b_pinned_collection.json](hdl4b_pinned_collection.json).
No `pre_script` ran, and no canonical source or reference was changed.

## Reproduction and pins

```sh
PYTHONDONTWRITEBYTECODE=1 python scripts/compare_hdl_pinned.py \
  --base /home/gabcro/Code/Processor_CI/RV-Bench \
  --audit /home/gabcro/Code/Processor_CI/hdl_audit.csv \
  --output docs/hdl4b_pinned_collection.json
PYTHONDONTWRITEBYTECODE=1 python scripts/compare_hdl_pinned.py \
  --base /home/gabcro/Code/Processor_CI/RV-Bench \
  --audit /home/gabcro/Code/Processor_CI/hdl_audit.csv \
  --output /tmp/hdl4b_representative_repeat.json \
  --keys ibex picorv32 VexRiscv flute_minimal F03x
```

Inspector was `a13c4e4fe1433abdf2fd855bcc8ae7b7bebb8179`, a clean
descendant of accepted `a88ba67`. RV-Bench root was
`/home/gabcro/Code/Processor_CI/RV-Bench` at
`bc479527debe00bee704f16a86b2ae739114adad`. The 202 published config
keys were unique. `references/expected_filters.csv` SHA-256 was
`ae22f3505fd56b9dd0ac420f82f673b7a6f20bab1f58a0b6459349d20659410c`;
`/home/gabcro/Code/Processor_CI/hdl_audit.csv` was
`293cc4b81723a049f21aabc6ae65781f941a7c26f9eaebc70235406bd06a6d4b`.
Host Python was 3.13.2. The installed frontends were Verilator 5.054 and
GHDL 6.0.0. The host Python had Cocotb 2.0.1; this route used Cocotb 2.1.0 in a temporary
environment.

Each saved row includes the config SHA-256, checkout HEAD, tracked-dirty flag,
selected and original paths, top, `pre_script` presence, missing paths,
legacy label, new label/status/source role, simulation HDLs, elapsed time,
and errors. All 202 checkout HEADs were available and tracked-clean. For
generated keys, `pre_script` presence is a role marker only.

## Independent representative review before collection

The five published HDL cells below were confirmed against the selected or
authored source at the pinned checkout. The historical audit marks all 202
rows supported, but that flag is not an independent 202-row accuracy review.

| Key | Config SHA-256 prefix | Checkout HEAD prefix | Reviewed source and SHA-256 prefix | Confirmed HDL | Preparation |
| --- | --- | --- | --- | --- | --- |
| `ibex` | `4bd90ca5` | `19592a1f` | `rtl/ibex_top.sv` `4ac2430f`; `module ibex_top` | SystemVerilog | 8/8 selected |
| `picorv32` | `5d1ebde8` | `87c89acc` | `picorv32.v` `08360509`; `module picorv32` | Verilog | 1/1 selected |
| `VexRiscv` | `0b93b78d` | `2130484f` | authored `src/main/scala/vexriscv/VexRiscv.scala` `46f33ef6`; prepared `VexRiscv.v` `465818cb` | SpinalHDL original, Verilog simulation | 1/1 selected |
| `flute_minimal` | `f3aded33` | `9b2b0565` | authored `src_Core/Core/Core.bsv` `f711c5c5`; `module mkCore` | Bluespec original, Verilog simulation | 17/29 generated files present |
| `F03x` | `35a38a22` | `c8d82f8b` | `klessydra-f0-3th/STR-Klessydra_top.vhd` `446834e8`; `entity klessydra_f0_3th_core` | VHDL | 9/9 selected |

These are 5/5 reviewed, resolvable confirmations for the new detector. Flute's
12 absent generated files limit simulation preparation, not original HDL
classification. The audit's cited evidence files also exist at these five
pins; their SHA-256 values are `bcbd0333` (Ibex), `08360509` (PicoRV32),
`adc21110` (VexRiscv), `9d6300ba` (Flute), and `8a1eabc0` (F03x), respectively.

## Saved collection and comparison

The one 202-key static pass took **30.858961 seconds** with zero setup, new
detector, or legacy exceptions. It produced 189 detected and 13 unresolved
main HDL results. Availability was 158 complete selected/original tuples,
39 keys missing prepared generated RTL, and five keys missing selected direct
RTL. Every source checkout was tracked-clean. Missing selected files do not
erase an independently resolved authored top: `riscv-simple` is an example.
The worker's first saved five-key repeat took 0.325939 seconds, but it omitted
the later-added `reference_assessment` annotation. After integration, the
committed helper was run once more on only those five keys with the command
above, writing `/tmp/hdl4b_verified_repeat.json` in 0.313394 seconds. All
five complete semantic rows, including that annotation, matched the saved
collection after excluding elapsed-time fields. The 202-key collection was
not repeated.

For the saved collection, a read-only projection of each `main_hdl` into a
temporary label report was evaluated by `scripts/compare_reference_csv.py`.
The exact projection and comparator commands are:

```sh
python - <<'PY'
import json
from pathlib import Path
rows = json.loads(Path('docs/hdl4b_pinned_collection.json').read_text())['rows']
root = Path('/tmp/hdl4b-csv-verified')
for row in rows:
    key = row['config']
    target = root / key / f'{key}_labels.json'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps({key: {'main_hdl': row.get('main_hdl')}},
                                 sort_keys=True) + '\n', encoding='utf-8')
PY
python scripts/compare_reference_csv.py \
  --reports-dir /tmp/hdl4b-csv-verified \
  --json-report /tmp/hdl4b-csv-verified-comparison.json
```

The supervisor ran these commands against the saved collection and reproduced
the same 182 HDL matches, seven discrepancies, and 13 unavailable HDL fields.
There were 202 valid projected reports, zero missing or invalid reports, and
202 nonempty published HDL cells: 182 raw matches, seven raw discrepancies,
13 unavailable and zero invalid HDL values. Across the other CSV columns,
which this HDL-only projection cannot assess, the comparator found 793
unavailable, 1,414 unreviewed, and 28 not-applicable cells. Those fields are
excluded from HDL accuracy. The audit calls all 202 rows supported; only five
rows received the independent source review above. The collection marks five
confirmed, 20 uncertain (the seven discrepancies and 13 unresolved rows),
and 177 unreviewed reference assessments. Thus the accuracy denominator is
**five confirmed rows**, not 182 raw matches or 202 audit rows.

The legacy flat labeler returned 89 Verilog, 45 SystemVerilog, 17 VHDL and
51 Unknown. The new detector returned 86 Verilog, 51 SystemVerilog, 17 VHDL,
20 Scala (Chisel), nine SpinalHDL, five Bluespec, one Python (Amaranth),
and 13 unresolved. Labels changed on 55 keys: 31 Unknown to recognized
frameworks, four Verilog to SpinalHDL, six Unknown to SystemVerilog, one
Unknown to Verilog, and 13 Unknown to explicit unresolved. The comparison is
semantic because the
legacy generated label is simulator routing, while `main_hdl` names authored
HDL. No representative previously detected direct language regressed.

Seven published/audit SystemVerilog cells conflict with a detected Verilog
top in `.v` files: `Anfield`, `Minimax`, `RISCV-RV32IM-AXI4-Lite-SoC`,
`e203_hbirdv2`, `riscv-simple`, `soft_riscv`, and `starsea_riscv`. All seven
were also Verilog under the legacy labeler. `soft_riscv` visibly contains
`logic` and `always_ff` in its selected `.v` top, so its reference has
source-language support beyond the suffix. The other six require full
source-language or compile-mode adjudication. These seven remain uncertain
against the detector's extension-based contract, not counted correct.

The 13 unresolved keys fall into six selected non-HDL entries (for example
`.h` header files: `Aquila`, `OpenXuantie_C906`, `PulseRain_RISCV_MCU`,
`T-Head_E902`, `T-Head_E906`, `openc910`), four unreadable selected sources
(`championnan_RISCV`, `hdu-riscv32`, `riscv_pipeline`, `tinyriscv`), two
generated configs without recognized original framework evidence (`Iguana`,
`cva6`), and one absent configured top (`simodense`). `Iguana` and `cva6`
also lack prepared generated RTL. `hdu-riscv32` lacks a selected source.
These are explicit unresolved/configuration/preparation classes, not detector
matches. No production regression is demonstrated by this pass; the
`soft_riscv` extension-versus-syntax conflict merits a separate reviewed
correction if the project chooses semantic syntax recognition.

## Representative simulator routes

The accepted native F03x normal checkpoint at
`docs/f03x_normal_v12_checkpoint.md` used GHDL 6.0.0, Cocotb 2.1.0 and a
150-second core timeout (175-second outer cap). Its original config SHA-256
`35a38a22...` and source HEAD `c8d82f8b...` exactly match this collection;
the checked `wrappers/F03x.vhd` byte SHA-256 at
`/home/gabcro/Code/Processor_CI/wrappers/F03x.vhd` remains
`a7c6dec66126748d8a3a04d40edb3768ff78ac998d38037cd25f9f298a71a575`.
That accepted run analyzed all nine ordered VHDL sources, elaborated and ran
`processorci_top`, and its final `ghdl -r` argv included
`-gPIPELINED_WISHBONE=true`. Cocotb's fixed test passed and the report
retained `main_hdl=VHDL`. Its XML was removed with the temporary build
directory; the saved checkpoint records explicit absence. Dynamic GPR and
datapath measurements were unavailable. No VHDL-to-Verilog conversion is
part of this route.

The accepted Ibex normal checkpoint at `docs/neutral_input_checkpoint.md`
used Verilator 5.054/Cocotb 2.1.0, source HEAD `19592a1f...`, the published
neutral v1.0 input and wrapper SHA-256 `ea5b567ae37fd6c74164b33161fdfcfe47992c5de89c4e2d610151b23ae7e88b`.
The current bounded run used that same source HEAD and wrapper SHA, with flat
config SHA-256 `4bd90ca5...` projected into a reviewed neutral v1.1 input
at `/tmp/hdl4b-ibex-current/ibex.json`, SHA-256
`e60a60bb8ba866a51b4be58fb2487d972ddabbf4cbcea75278ec3380096f7cf3`.
The input selected the flat `sim_files` order, five include directories,
`ibex_top`, `PIPELINED_WISHBONE`, and Verilator language `1800-2023`.
The wrapper was `/home/gabcro/Code/Processor_CI/wrappers/ibex.sv`.

One current normal CLI invocation used Cocotb 2.1.0 in
`/tmp/hdl4b-cocotb-2.1`, Verilator 5.054, `--core-timeout 150`,
`--core-idle-timeout 60`, and an external 175-second wall limit.
The exact CLI argv is saved at `/tmp/hdl4b-ibex-current/cli_argv.json`.
It exited 0 after **19.035822 seconds**, including one Verilator build and
one Cocotb test (`TESTS=1 PASS=1 FAIL=0 SKIP=0`). The neutral report at
`/tmp/hdl4b-ibex-current/output/ibex/ibex_labels.json` has SHA-256
`a4e5282ff839a57403da2995229eafb244b557370b7da2942a80bc6babff894d`,
`simulation.state=completed`, `simulation.phase=simulation`, and static
`main_hdl=SystemVerilog` with `hdl_status=detected`. It records four
frontend calls: `--version`, the compile argv below, and two `-V` probes.
The compile argv is quoted here exactly as a JSON array:

```json
[
  "/usr/bin/verilator",
  "-cc",
  "--exe",
  "-Mdir",
  "sim_build",
  "--top-module",
  "processorci_top",
  "+1800-2023ext+.sv",
  "-Wno-fatal",
  "-Wno-lint",
  "--trace",
  "--trace-structs",
  "--trace-underscore",
  "-DSIMULATION",
  "-DPIPELINED_WISHBONE",
  "--language",
  "1800-2023",
  "-I/home/gabcro/Code/Processor_CI/RV-Bench/cores/ibex/rtl",
  "-I/home/gabcro/Code/Processor_CI/RV-Bench/cores/ibex/vendor/lowrisc_ip/ip/prim_generic/rtl",
  "-I/home/gabcro/Code/Processor_CI/RV-Bench/cores/ibex/vendor/lowrisc_ip/ip/prim/rtl",
  "-I/home/gabcro/Code/Processor_CI/RV-Bench/cores/ibex/vendor/lowrisc_ip/ip/prim_xilinx/rtl",
  "-I/home/gabcro/Code/Processor_CI/RV-Bench/cores/ibex/vendor/lowrisc_ip/dv/sv/dv_utils",
  "--timescale",
  "1ns/1ps",
  "--vpi",
  "--public-flat-rw",
  "--prefix",
  "Vtop",
  "-o",
  "Vtop",
  "-LDFLAGS",
  "-Wl,-rpath,/tmp/hdl4b-cocotb-2.1/lib/python3.13/site-packages/cocotb/libs -L/tmp/hdl4b-cocotb-2.1/lib/python3.13/site-packages/cocotb/libs -lcocotbvpi_verilator",
  "/home/gabcro/Code/Processor_CI/RV-Bench/cores/ibex/vendor/lowrisc_ip/ip/prim_generic/rtl/prim_ram_1p_pkg.sv",
  "/home/gabcro/Code/Processor_CI/RV-Bench/cores/ibex/vendor/lowrisc_ip/ip/prim/rtl/prim_count_pkg.sv",
  "/home/gabcro/Code/Processor_CI/RV-Bench/cores/ibex/vendor/lowrisc_ip/ip/prim/rtl/prim_cipher_pkg.sv",
  "/home/gabcro/Code/Processor_CI/RV-Bench/cores/ibex/vendor/lowrisc_ip/ip/prim/rtl/prim_util_pkg.sv",
  "/home/gabcro/Code/Processor_CI/RV-Bench/cores/ibex/vendor/lowrisc_ip/ip/prim/rtl/prim_mubi_pkg.sv",
  "/home/gabcro/Code/Processor_CI/RV-Bench/cores/ibex/rtl/ibex_pkg.sv",
  "/home/gabcro/Code/Processor_CI/RV-Bench/cores/ibex/vendor/lowrisc_ip/ip/prim/rtl/prim_secded_pkg.sv",
  "/home/gabcro/Code/Processor_CI/RV-Bench/cores/ibex/rtl/ibex_top.sv",
  "/home/gabcro/Code/Processor_CI/wrappers/internal/ahblite_to_wishbone.sv",
  "/home/gabcro/Code/Processor_CI/wrappers/internal/axi4lite_to_wishbone.sv",
  "/home/gabcro/Code/Processor_CI/wrappers/internal/axi4_to_wishbone.sv",
  "/home/gabcro/Code/Processor_CI/wrappers/ibex.sv",
  "/tmp/hdl4b-cocotb-2.1/lib/python3.13/site-packages/cocotb/share/lib/verilator/verilator.cpp"
]
```

The build directory and Cocotb results XML were removed by normal CLI
cleanup, so no XML file remains under the saved attempt. The CLI's normal
result check and stdout pass summary provide the test outcome; the saved
`cli_stdout.log` and `cli_stderr.log` retain command and warning evidence.
The single-report CSV evaluator found four matches, no discrepancies,
one unavailable field, and seven unreviewed fields; only its HDL match
is relevant to this gate. The current route completed without an unexplained
Verilog/SystemVerilog regression.

## Gate disposition

The one pinned collection, five-row independently reviewed accuracy
denominator (5/5), all disagreement classes, exact-pin native VHDL checkpoint,
and one bounded current Ibex Verilator/Cocotb success satisfy the original
HDL-4B gate. **Recommend HDL-4B acceptance**, subject to coordinator review.
The 20 uncertain and 177 unreviewed reference rows are not counted as
correct detections. No production correction is bundled here; `soft_riscv`
and the other `.v`/SystemVerilog disagreements are recorded for separate
adjudication. M2-OBS remains separate.
