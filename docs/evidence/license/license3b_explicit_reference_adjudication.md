# Seven explicit-source disagreements with the generated License audit

Date: 2026-12-11. This review rechecks seven of the 26 selected-main
disagreements against the saved source HEADs, selected processor-top files,
and project notices. The generated audit labels remain immutable historical
inputs. The corrected expressions below describe the selected processor
source, not every transitive dependency or a legal opinion about the whole
repository.

| Config | Source HEAD and decisive pinned evidence | Generated audit label | Source-backed selected expression |
| --- | --- | --- | --- |
| NOEL-V | `46010c63148aa63d45051a8ed76abc0ff2af3e90`; `lib/gaisler/noelv/subsys/noelvcpu.vhd` SHA-256 `78e78ad93528e1eafe0cb377a2c83d576e19e0f0cd01a6ea0a307fc98e589265`: processor-top header elects version 2 or any later version. | `GPL-3.0` | `GPL-2.0-or-later` |
| ReonV | `c529828eae1b134a5f8d462a8c73644e5e63eaef`; `lib/gaisler/leon3v3/leon3x.vhd` SHA-256 `92a2733214d6d9a7891809ffc443ce748dcd0021d5017f240c0c17fbc277f987`: processor-top header elects version 2 or any later version. | `GPL-3.0` | `GPL-2.0-or-later` |
| Sargantana | `403975c8a3c64c8eb369021a1ac2a374e5df441b`; `rtl/top_drac.sv` SHA-256 `f55bca175729b291ab45e67cec6e1d58a3d53992fa54089605c26e1df78a0b35`: explicit top-source SPDX tag. | `SHL-2.1` | `Apache-2.0 WITH SHL-2.1` |
| Vicuna | `debfb03a74b13dc0b212084eb13027345cd5b5f3`; `rtl/vproc_top.sv` SHA-256 `f4e1a2a4c73304a4906fe08298a4a43e99db11a3c05146026f3f15535b0df93c`: explicit top-source SPDX tag. | `SHL-2.1` | `Apache-2.0 WITH SHL-2.1` |
| airisc_core_complex | `af8bc31ba947875f709bd7cfe97b5ae0e68b87fc`; `src/airi5c_core.v` SHA-256 `ea6727a5c3d92743d8f3af069851b8f2dec3e59151e60ec525f19ba1c33a7273`: explicit top-source SPDX tag. | `SHL-2.1` | `Apache-2.0 WITH SHL-2.1` |
| dv-cpu-rv | `253d2c1fafab0db07ff577ce7c59f790c7e91ff6`; `README.md` SHA-256 `efde88e16d5c1ac4c598fa6cf2810afea73049076810a1bfa5832fabdbfa78b1`: line 94 explicitly allows version 3 or any later version. | `GPL-3.0` | `GPL-3.0-or-later` |
| scr1 | `ebb5e3551a9d93c0ee95f0b767dd878b8927e702`; `src/core/scr1_core_top.sv` SHA-256 `27f06641ee2a04fdbc38ad93ba0e19f2153398c8ec00101b5500bfcd368a11a4` points to root `LICENSE` SHA-256 `6823a19d8397f32c94d1197c0b1e917d93d5f2efdfcb10ef0deb6afd9bc15da7`; `README.md` SHA-256 `18eeb2fa460c0e6d4aea6c4015d51c62e315a9a87d1738f0b6c5a281c5259596` names the SHL project license. The exact root text matches the pinned SHL-2.0 exception after BOM/blank-line normalization. | `SHL-2.0` | `Apache-2.0 WITH SHL-2.0` |

The four SHL labels in the audit name an exception without the base Apache
license; the [SPDX exception index](https://spdx.org/licenses/exceptions-index.html)
lists SHL-2.0 and SHL-2.1 as exceptions, and the
[SHL-2.1 entry](https://spdx.org/licenses/SHL-2.1.html) provides the
`Apache-2.0 WITH SHL-2.1` notice form. The two GRLIB top notices elect GPL-2.0-or-later despite a GPLv3
root-body copy. The dv-cpu-rv README expressly elects GPL-3.0-or-later;
its GPLv3 body alone would not establish that election. Earlier detailed
reviews are `docs/license3b_grlib_top_review.md`,
`docs/license3b_scr1_review.md`, `docs/license3b_32_followup_review.md`,
`docs/license3b_45_followup_review.md` and
`docs/license3b_54_followup_review.md`.

All seven current Inspector mains already equal the source-backed expressions
in this table. These seven raw audit disagreements are therefore reference
corrections, not detector misses. The historical 173 supported-reference
denominator and raw 130/173 agreement remain unchanged; this document is a
review overlay, not a rewritten audit or an exhaustive adjudication of the
remaining 19 selected-main disagreements. The 17 null mains remain separate.
