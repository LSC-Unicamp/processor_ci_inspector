# Remaining 23 unresolved License mains

This is the snapshot before the NOEL-V and ReonV top-source correction.
`docs/license3b_grlib_top_review.md` and `docs/license3b_scr1_review.md`
record subsequent corrections; the current disposition has **20**
unresolved mains.

Date: 2026-12-11. This is a follow-up to the pinned one-time 202-config
LICENSE-3B comparison. It reviews the 23 supported-audit rows with no
current main after the Minerva exact-text correction. The original class
reports in `docs/license3b_text_class_review.md`,
`docs/license3b_scope_class_review.md` and
`docs/license3b_reference_class_review.md` contain the per-source HEAD and
document SHA-256 evidence. Those audit labels are hypotheses, not detector
ground truth. No full collection was repeated.

| Rows | Count | Reason a main is still unresolved |
| --- | ---: | --- |
| AUK-V-Aethia, NOEL-V, SprintRV, arRISCado, nucleusrv, phoeniX, riscv-proc, riscv-processor, ritter-soc | 9 | The GPL body does not elect only versus or-later; the audit's bare GPL-3.0 label is insufficient. |
| Fuxi | 1 | README says “GPLv3” and the root supplies the GPL v3 body, but neither elects only versus or-later. |
| ReonV, Stardusten_riscv, simple_riscv_cpu | 3 | Complete GNU versioned bodies do not by themselves elect only versus or-later for the processor. |
| Ridecore, mriscv | 2 | The applicable document contains distinct grant/disclaimer blocks; a standard BSD or MIT label would discard substantive terms. |
| cva6 | 1 | Three peer root documents have different terms and no demonstrated processor-specific precedence. |
| PulseRain_RISCV_MCU, riscv-boom, rocket-chip, Rift2Core | 4 | Commercial/alternative or same-tier documents do not establish the audit's proposed `OR`/`AND` expression or a single main. |
| cva5 | 1 | The pinned project Solderpad README conflicts with root Apache terms; `docs/license3b_cva5_conflict_review.md` records both. |
| e603_hbird | 1 | The academic-use notice lacks a complete applicable license document. |
| scr1 | 1 | Its root file is Solderpad 2.0 wraparound text referring to Apache-2.0; the current verifier has no reviewed whole-text reference for that file, and bare SHL-2.0 is not a standalone SPDX license ID. |

Minerva is now separate: its complete root document, README and generated
Amaranth source profile support `LicenseRef-Minerva-Project-Text` exactly.
That document includes an “otherwise noted” contribution paragraph, so the
audit's BSD-2-Clause label is not copied. The one-key rerun and negative
controls are in `docs/license3b_minerva_review.md`.

The merged audit-reference count remains **129/173**. The **44** raw
differences now comprise **23** unresolved mains and **21** selected mains
whose source-backed expression or exact local text differs from the survey
label. A disagreement is not automatically a detector error; some audit
labels are incomplete or combine roles. No broader matcher rule or guessed
GNU/compound expression was added.
