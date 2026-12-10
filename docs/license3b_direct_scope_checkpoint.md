# LICENSE-3B direct processor notice checkpoint

Date: 2026-12-10. This bounded follow-up uses the ranked direct-notice cases in
`docs/license3b_scope_class_review.md`, the independently cited root files in
`license_audit.csv` (SHA-256 `c502f09cf14834213fdb0f85f8c5fd28dc4d8abcca442f0b8a0b82d63ea096a6`),
and the source-identity check `8d83db6`. It does not rerun the 202-config
collection or treat the independent audit as legal ground truth.

| Configs | Source HEAD | Root document SHA-256 | Reviewed result |
| --- | --- | --- | --- |
| RISCV_Pipeline_Core / RISCV_Single_Cycle_Core | `4c006ac2a4e5326253f668894e9a237327391e49` / `d7238be3d8d9f840e4a251730e38ab48f16ffcff` | `949f5e221071c9efc8fdfb038443ca4c0d816534413068cf215ee4192235a9d1` | Apache-2.0 |
| Taiga | `f267becc82245b4d100b8ae752def5b5a9bf1dcf` | `7469dea44c718c4e87b30bbc4cbfceeba0cd287f49af0d0d52dbd9040829b1c8` | Apache-2.0 |
| drim-s | `d9e9352f68a21be1641a05265660d7b019d47ff5` | `7fc89bf6973da9820465e7ccc70e526fba370c9b4c539f7e60cba195e3b19698` | MIT |
| friscv | `5bf6d1d0e63c99278763eb3803e7fc717ea2f1ba` | `195464f3263b03a13c46458925dcbe7edd014120056cea88504b7a1f7d3643fc` | MIT |
| riscv-atom | `8596cc01c497ae10f303031f5c359c594df80db3` | `4dee0cf6f23eb759576be59dff62d1acbb213a9c96407bc73549862e3c55db01` | MIT |
| riscv32-cpu-chisel | `8fbcf8d1433092076998a85637368311793844af` | `03a26b06d224380a02bf100e05fff3b2dfc71b14d4e2fa685ec9963a87563c22` | MIT |

Each cited root document is complete and its README applies the same license
to the project or processor. Compared with the pinned SPDX family text, the
Apache documents fill the appendix owner/year notice. The MIT documents fill
owner/year; drim-s omits the nonoperative title and riscv32-cpu-chisel changes
its capitalization. Their grant, permission conditions and warranty text are
otherwise unchanged. Six exact byte sequences were added to the strict
reference map in `f32e034`; there is no general notice parser or owner wildcard.
`tests/test_license3b_direct_scope_batch.py` pins every SHA-256, checks each
positive and a substantive grant mutation, and verifies that a nearer
unrecognized component document or an explicit top-source SPDX declaration
still takes precedence. The focused command

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q \
  tests/test_license3b_direct_scope_batch.py tests/test_license3b_dominant_refs.py \
  tests/test_license_text_adapter.py tests/test_license2c_matrix.py
```

passed **101/101**. The only seven affected selections were then compared with
the independent audit using `scripts/compare_license_only.py --keys`; the same
eight-key call included RudolV as an unchanged negative control. Exact output
is `docs/license3b_direct_scope_targeted.json`, SHA-256
`2c96859e2de3daf667f255597fb007d39c69771e095468d5868f4929b4da13a5`,
at Inspector `f32e0345e33bf04533e085a05f2a409b18f8602f`. All seven
selected rows now infer the cited main ID from the root LICENSE or LICENSE.txt.
Five have complete scans; friscv and riscv32-cpu-chisel remain incomplete due
to other unrecognized documents. The targeted result establishes main-ID
agreement, not complete other-license inventory.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 scripts/compare_license_only.py \
  --base /home/gabcro/Code/Processor_CI/RV-Bench \
  --audit /home/gabcro/Code/Processor_CI/license_audit.csv \
  --output docs/license3b_direct_scope_targeted.json \
  --keys RISCV_Pipeline_Core RISCV_Single_Cycle_Core Taiga RudolV \
         drim-s friscv riscv-atom riscv32-cpu-chisel
```

RudolV remains unresolved. Its root ISC document SHA-256
`0506ba997b7ccd99da3906884b441fa4f34517a262ec97746b668c9f9364f14f`
uses `THE AUTHOR` where the pinned ISC text names `ISC` in warranty/liability
clauses. The README names ISC, but this wording is outside the approved benign
variation boundary. The targeted call left `new_main=null` and
`new_status=unrecognized`; no ISC pin was added. Mixed-role Risco and the
changed-term FemtoRV cases were outside this batch.

Merged supported-reference main agreement moves from **100/173** to
**107/173**. The other **66** differences include 19 unresolved README notices,
15 strict-text misses, nine shared-body GPL election ambiguities and separate
scope/reference conflicts. LICENSE-3B remains Open.
