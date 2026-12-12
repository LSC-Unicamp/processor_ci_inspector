# LICENSE-3B complete MIT class correction

Date: 2026-12-10. This is one bounded class correction under the frozen
LICENSE-3B comparison, based on the 52-row read-only complete-text review
`50ae20a`. The other two read-only class reports were integrated as
`8f71f65` (README/component scope) and `45d62f3` (reference/nomination).
All three reports cover their original 110-row partition with exact source
HEADs and cited-file SHA-256 values. They are evidence, not main-ID changes.

The 21 MIT rows below were the complete-text report's MIT candidates:

`Anfield`, `Pequeno-Risco-5`, `RISC-V_Angelo`,
`RISCV-RV32IM-AXI4-Lite-SoC`, `RISCV_Verilog`, `Rudi-RV32I`, `SparrowRV`,
`Tiny-RISCV-CPU`, `VexiiRiscv`, `Zhulong-RISCV-CPU`, `chiselv`, `harv`,
`hornet`, `learn-rv32i-asap`, `microrv32`, `mystic_riscv64`, `nox`,
`riscv-core`, `riscv-multi-core-lotr`, `riscv_fpga`, `riscv_pipeline`.

I independently compared each cited complete document word by word with
the pinned SPDX MIT text. Twenty have exactly one difference: the filled
`<year> <copyright holders>` line. `microrv32` additionally omits the
nonoperative `MIT License` title. Their grant, notice-preservation condition
and disclaimer words are otherwise identical. The complete source bytes
were copied to 21 separate references in `src/license_text_reference/`;
`tests/test_license3b_mit_class_batch.py` pins every file's SHA-256, verifies
recognition via `_document_ids` and `discover_licenses`, and changes each
grant to noncommercial use as a substantive negative that must remain
unrecognized. No owner-line wildcard or fuzzy threshold was added.

Production/test commit `5868f39` passed:

```sh
PYTHONDONTWRITEBYTECODE=1 python -m pytest -q -p no:cacheprovider \
  tests/test_license3b_mit_class_batch.py tests/test_license3b_dominant_refs.py \
  tests/test_license_text_adapter.py tests/test_license2c_matrix.py
```

Result: **114/114** focused tests. Only the 21 named configs were rerun after
that commit with `scripts/compare_license_only.py --keys`. The exact artifact
is `docs/license3b_mit_class_targeted.json` (SHA-256
`3cfddbaec51726de42157671c3d85fd5fac5e2496ec4c1af6ffd6b0c4df9fb05`,
`inspector_head` `5868f39ca66949563072126902940383cb5a5d5f`). All 21 now select
`MIT` from the reviewed complete root document and agree with the independent
audit. Thirteen report `scan_complete=true` and eight have incomplete
repository coverage; the result establishes main selection, not exhaustive
additional-license inventory.

The merged comparison advances from **63/173** to **84/173**
supported-reference main agreements. **89** differences remain, including 31
other raw-expected strict-text misses. The one-time 202-config collection
artifact is unchanged. LICENSE-3B remains Open for the remaining original
comparison differences and reference adjudication; no legal accuracy claim
follows from these targeted results.
