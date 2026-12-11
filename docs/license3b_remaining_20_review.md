# Current unresolved License mains

This is the snapshot before Ridecore and MRiscv exact-text selections.
`docs/license3b_remaining_18_review.md` is the current unresolved set.

Date: 2026-12-11. The merged disposition has **20** supported-audit rows
without a selected main after the NOEL-V, ReonV and SCR1 corrections.
Per-source citations and hashes remain in the three
`docs/license3b_{text,scope,reference}_class_review.md` reports. The
independent audit labels are not treated as proof.

| Rows | Count | Missing evidence |
| --- | ---: | --- |
| AUK-V-Aethia, SprintRV, arRISCado, nucleusrv, phoeniX, riscv-proc, riscv-processor, ritter-soc | 8 | GNU body text or a bare GPL version does not elect only versus or-later. A bounded scan of their selected source files found no explicit election. |
| Fuxi, Stardusten_riscv, simple_riscv_cpu | 3 | Fuxi's “GPLv3” README and the versioned GNU bodies do not specify only/or-later; selected-source scan found no election. |
| Ridecore, mriscv | 2 | Applicable documents mix distinct grants/disclaimers; a standard BSD or MIT ID would omit terms. |
| cva6 | 1 | Three peer root documents have different terms without demonstrated processor-specific precedence. |
| PulseRain_RISCV_MCU, riscv-boom, rocket-chip, Rift2Core | 4 | Alternative or same-tier documents do not prove the audit's compound `OR`/`AND` expression or a unique main. |
| cva5 | 1 | Its project Solderpad notice conflicts with the root Apache document. |
| e603_hbird | 1 | Academic-use notice has no complete applicable processor-license document. |

The source scan checked the configured files for explicit “either version,”
“at your option ... later,” “only version,” and GNU `-only`/`-or-later`
phrases; it is bounded evidence, not a claim about every file in those
repositories. The exact GRLIB top notices and SCR1 project notice did provide
the missing evidence for three other rows and are recorded separately in
`docs/license3b_grlib_top_review.md` and `docs/license3b_scr1_review.md`.

Raw audit-reference agreement remains **129/173** with **44** differences:
20 unresolved mains and 24 selected source-backed audit disagreements. The
accepted one-time LICENSE-3B comparison was not rerun. These counts compare
against a fallible audit; they do not measure legal accuracy.
