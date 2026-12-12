# Top-file language and source-set compile dialect

Date: 2026-12-12. This follows the [20-row language investigation](hdl_202_language_adjudication.md).
The flat-config comparison uses the same 202 config hashes and 176 tracked-clean
RV-Bench checkout HEADs. It runs no generator, preprocessor, HDL compiler or
simulator.

The public `main_hdl` field is now the canonical **whole compile-set language**
for direct RTL with a unique configured top. SystemVerilog absorbs Verilog
when any configured authored unit needs SystemVerilog syntax. Generated
designs still report their authored framework or authored RTL as before.
The new fields keep the top-file information separate:

| Field | Meaning |
| --- | --- |
| `top_file_language` | Top file's configured suffix/override language, even when the compile set needs a wider dialect |
| `top_file_compile_dialect` | Static syntax dialect of that top file, including SystemVerilog constructs inside `.v` |
| `source_set_compile_dialect` | Static dialect required by the configured direct authored source set; SystemVerilog absorbs Verilog, while a VHDL/Verilog mixture is unresolved |
| `source_set_dialect_evidence` | One decisive path, feature and line when applicable, source count, role, and `preprocessor_evaluated=false` |

The scanner masks comments and strings, accepts explicit `.sv` and `.svh`
sources or overrides, and detects bounded SystemVerilog syntax in `.v`
sources: `logic` declarations, `always_ff`/`always_comb`/`always_latch`,
packages, types, interfaces, and `unique`/`priority` decisions. An unsupported,
missing, or unreadable compilation unit cannot produce a dialect. It does
not interpret conditional preprocessing, transitive includes, or compiler
acceptance. In particular, e203's `always_comb` is inside a conditional
branch; the static field reports its presence, not whether a chosen compile
enables that branch.

For the reviewed audit comparison, direct RTL with a detected top uses
`source_set_compile_dialect`, which now equals its canonical `main_hdl`.
Generated designs continue to compare their authored `main_hdl`, and
unresolved tops stay unresolved. The saved report records
`hdl_compared_value` and `hdl_comparison_basis` on every evaluated row.

## The eight former disagreements

All eight pinned source sets contain SystemVerilog evidence. Their canonical
`main_hdl` is now SystemVerilog and matches the unchanged audit labels. Their
top files still carry a Verilog `.v` language assignment. `Minimax` and
`soft_riscv` also need SystemVerilog in the top file itself.

| Config | Top file language | Top file dialect | Source-set decisive evidence |
| --- | --- | --- | --- |
| Anfield | Verilog | Verilog | `Pipeline/RegFile.v:34`, `logic` in DPI-C declaration |
| Minimax | Verilog | SystemVerilog | `rtl/minimax.v:71`, `logic` |
| RISCV-RV32IM-AXI4-Lite-SoC | Verilog | Verilog | `axi4_lite_addr_map_pkg.sv`, configured `.sv` package |
| championnan_RISCV | Verilog | Verilog | `CacheSrcCode/cache.sv`, configured `.sv` source |
| e203_hbirdv2 | Verilog | Verilog | `sirv_gnrl_dffs.v:264`, conditional `always_comb` |
| riscv-simple | Verilog | Verilog | `core/memory/MemLoad.v:12`, `logic` |
| soft_riscv | Verilog | SystemVerilog | `rtl/typePack.v:1`, package; top also uses `logic` and `always_ff` |
| starsea_riscv | Verilog | Verilog | `rtl/core/wb.v:15`, `always_comb` |

This is source-text agreement, not an eight-design compilation result. The
golden CSV now marks these eight source-backed audit rows confirmed under
that limited definition. The prior nine recovered rows and five original
representatives bring the independently reviewed HDL matches to 22.
The three remaining unresolved keys are Iguana, cva6 and simodense, whose
top/preparation gaps are described in the earlier investigation.

The later [canonical-language delta](../static/static_audit_canonical_delta.json)
records the explicit choice to publish the whole compile-set dialect as
direct RTL `main_hdl`. It changed those eight canonical values and no HDL
comparison or License main.
