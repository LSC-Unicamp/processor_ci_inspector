# HDL audit investigation for the 20 nonmatching configurations

Date: 2026-12-12. This review uses the 202 pinned flat configs and tracked-clean
RV-Bench checkouts in [the original comparison](../static/README.md). It reads
configured source only: no `pre_script`, compiler, or simulator was run. The
source identities and audit values are in
[the reviewed HDL CSV](../../../golden_cases/hdl_audit_reviewed.csv).

## Nine source-backed matches recovered

The top scanner previously stopped at the first `.h` or `.vh` entry, although
these are included headers rather than compilation units. It also stopped on
damaged non-UTF-8 bytes that occur solely in comments in four configurations.
It now skips only `.h` and `.vh` entries while finding the top, and masks
non-ASCII comment bytes only when strict UTF-8 decoding fails. Bytes in HDL
code and strings still fail closed. The selected top is unique in each of the
following pinned source sets. Their survey labels are now independently
confirmed; no label value was changed.

| Config | First blocker | Unique configured top declaration (line; SHA-256 prefix) | Confirmed HDL |
| --- | --- | --- | --- |
| Aquila | `.vh` header | `hw/ip_repo/aquila/hdl/core_rtl/aquila_top.v` (66; `b16e32aa3528c0f8`) | Verilog |
| OpenXuantie_C906 | six `.h` headers | `C906_RTL_FACTORY/gen_rtl/cpu/rtl/aq_top.v` (20; `a48f5540756268fd`) | Verilog |
| PulseRain_RISCV_MCU | three `.vh` headers | `submodules/FRV2100/source/PulseRain_Reindeer_core.sv` (22; `7cd297e264654caf`) | SystemVerilog |
| T-Head_E902 | `.h` header | `E902_RTL_FACTORY/gen_rtl/cpu/rtl/openE902.v` (15; `8a3e933deae889ce`) | Verilog |
| T-Head_E906 | five `.h` headers | `E906_RTL_FACTORY/gen_rtl/cpu/rtl/pa_core_top.v` (15; `b8ddb049d6ff7e63`) | Verilog |
| hdu-riscv32 | GBK bytes in comments | `lab-10/code/top.v` (23; `c3138c03aad4853c`) | Verilog |
| openc910 | two `.h` headers | `C910_RTL_FACTORY/gen_rtl/cpu/rtl/ct_top.v` (20; `06a0a5b250abc5d2`) | Verilog |
| riscv_pipeline | damaged UTF-8 in comments | `vivado/xgriscv_pp.v` (17; `cd4cab758ddeaeef`) | Verilog |
| tinyriscv | GBK bytes in comments | `rtl/core/tinyriscv.v` (20; `ca9e8e0ea27f82a7`) | Verilog |

## Eight remaining disagreements have different language scopes

The current `main_hdl` detector identifies the language associated with the
unique configured top declaration, normally by its file extension. The audit
also considers syntax in other selected files and syntax inside `.v` files.
These are distinct questions. The source facts below support retaining the
audit labels while leaving their comparison status uncertain. Changing
`main_hdl` to match them requires an explicit source-set dialect contract and
a decision about conditional code and mixed Verilog/SystemVerilog sets.

| Config | Top file | Source-set evidence for SystemVerilog |
| --- | --- | --- |
| Anfield | `Balotelli.v` | selected `Pipeline/RegFile.v` lines 34, 45 use DPI-C declarations with `logic` |
| Minimax | `minimax.v` | the top itself uses `logic` at line 71 and `unique case` at lines 312, 320, 357 |
| RISCV-RV32IM-AXI4-Lite-SoC | `riscv_soc_top.v` | 16 selected `.sv` files; `axi4_lite_addr_map_pkg.sv` declares a package at line 1 |
| championnan_RISCV | `RV32ICore.v` | selected `CacheSrcCode/cache.sv` declares an `enum` at line 35; damaged comment bytes no longer block the top scan |
| e203_hbirdv2 | `e203_core.v` | selected `sirv_gnrl_dffs.v` has `always_comb` at line 264 under `!FPGA_SOURCE && !DISABLE_SV_ASSERTION` |
| riscv-simple | `CPU.v` | selected `ImmGen.v` line 9 and memory files declare `logic` ports or variables |
| soft_riscv | `cpu_top.v` | the top uses `logic` and `always_ff`; selected `typePack.v` declares a package |
| starsea_riscv | `starsea_core.v` | selected `rtl/core/wb.v` uses `always_comb` at line 15 |

The earlier e203 audit note cited the word `interface` inside a conditional
error message. That word is not SystemVerilog syntax evidence. Its golden CSV
evidence path and note now point to the selected `always_comb` statement and
state the condition. This corrects the citation without asserting that every
build enables that branch.

## Three configuration or preparation gaps

| Config | Exact gap | Needed evidence |
| --- | --- | --- |
| Iguana | `top_module=cva6` is absent from the five listed authored `.sv` files; the selected Bender checkout files are unprepared | A pinned prepared source set or a source-backed correction to the configured top/original files |
| cva6 | `top_module=cva6_processorci` is absent from the 117 listed authored files and generated selected wrapper is unprepared | The pinned generated wrapper and its source association after preparation |
| simodense | Config selects only `FPGA_Implementation_AXI_peripheral/system.v`, which lacks `module Core`; that module occurs at line 294 of unlisted `FPGA_Implementation_AXI_peripheral/cpu.v` | Correct the source list or top, then verify the selected set |

The detector does not infer a top from other files in the checkout or from a
generator's intended output. These three rows remain unresolved until their
inputs are corrected or prepared. None of the eight disagreement labels or
three unresolved labels was rewritten to match a detector result.

The later [source-set dialect resolution](hdl_202_dialect_resolution.md)
adds a separate static dialect field and resolves the eight comparison
disagreements without changing these historical top-file observations.
