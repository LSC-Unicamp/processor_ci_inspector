# Review of the 45 remaining License comparison differences

Date: 2026-12-11. This follows the 48-row review at `6fed916`. The original
202-config collection and the frozen 21-gate denominator are unchanged. The
LLM-assisted audit is a reference to check, not a source of license truth.

## Six newly supported main selections

| Configurations | Evidence and bounded correction | Selected main |
| --- | --- | --- |
| `sodor_1stage`, `sodor_2stage`, `sodor_3stage`, `sodor_5stage` | All four pinned configurations use the same complete root `LICENSE` (SHA-256 `60d5d1530a4b0336dd5e968ce06a84b587e3d0b99789892c1f13ab68485acd5f`). The Regents warranty and liability paragraphs differ from BSD-3-Clause. `522875e` bundles those exact bytes as a local reference and requires the detected Scala (Chisel) `Core` original-source job with the reviewed 17, 18 or 20 authored paths. Changed clauses and nearer or peer documents fail closed. | `LicenseRef-Sodor-Regents-Terms` (`inferred`) |
| `black-parrot` | Its complete root `LICENSE` (SHA-256 `b0ace3b667b34d741066fbf836b7ddaaccf0240fe469a986e580163ea014e69b`) changes the protected party in the liability term. `522875e` bundles the exact text and requires the uniquely resolved `bp_top/src/v/bp_unicore.sv` top; changed liability text or top fails closed. | `LicenseRef-BlackParrot-UW-Terms` (`inferred`) |
| `Sargantana` | The configured 151-file SystemVerilog list contains two `.svh` headers. Before `ed27dfa`, HDL discovery stopped at their unknown suffix and never checked the unique `rtl/top_drac.sv` declaration. The selected top (source HEAD `403975c8a3c64c8eb369021a1ac2a374e5df441b`) has a complete leading `SPDX-License-Identifier: Apache-2.0 WITH SHL-2.1` declaration. Recognizing `.svh` as SystemVerilog permits the existing exact-top and header checks. | `Apache-2.0 WITH SHL-2.1` (`detected`) |

The six-key-only `docs/license3b_45_followup_targeted.json` pins the source
HEADs, config hashes, Inspector code commit `ed27dfa`, selected evidence,
statuses and zero evaluation errors. The full static License and HDL-discovery
suite passed **369/369**. No simulation or 202-config collection rerun was
made. `docs/license_local_reference_contract.md` defines the two new local IDs
and exact packaged texts.

The three other pinned configurations containing `.svh` paths were rerun only
as suffix-change controls in `docs/license3b_45_svh_controls.json`:
`Cores-VeeR-EL2` remains Apache-2.0, `Croc` remains SHL-0.51, and `cva6`
remains unresolved with mixed document evidence. None gained a new main.

These six cases were unresolved before this review, but the audit's five
BSD-3-Clause labels and bare `SHL-2.1` label disagree with the source-backed
selections. They are **not** counted as audit-reference agreements. The merged
count remains **128/173 agreements and 45 differences**: 37 unresolved mains
and eight selected mains that disagree with the audit. Among the latter,
`airisc_core_complex` and `Sargantana` have explicit Apache-with-SHL source
expressions, `dv-cpu-rv` explicitly elects GPL-3.0-or-later, and the five
new local references preserve changed operative terms. A bare exception or
deprecated GNU shorthand is not promoted to an exact expression.

## Remaining 37 unresolved mains

The earlier source, scope and reference reviews were checked against every
remaining row in `docs/license3b_dispositions.csv`:

| Disposition | Rows | Specific unresolved boundary |
| --- | ---: | --- |
| README notice | 10 | Six Risco configurations assign different hardware, software and documentation roles while local CERN/CC copies alter the reviewed texts. Fuxi has no GPL version election; Vicuna lacks original-top attribution; cva5's project notice conflicts with its cited Apache root; minerva has additional terms. |
| GNU reference election | 9 | Shared GPLv3 body or generic version text cannot elect only versus or-later; NOEL-V also has conflicting dependency headers. |
| Complete document unverified or altered | 7 | ReonV, Stardusten and simple_riscv_cpu need GNU/LGPL election. Ridecore and riscv change operative terms; cva6 and mriscv have mixed or nearer document scope. |
| Other or ambiguous nomination | 4 | PulseRain has incomplete GPL/commercial terms; Vroom's generated-job top and imported components need role resolution; Rocket and BOOM have separate BSD and Apache texts without evidence for `AND`. |
| Nearer component terms | 4 | Four FemtoRV variants have changed nearer component liability terms. |
| Same-tier mixed documents | 1 | Rift2Core's Apache and Anti-996 texts do not establish a single `AND` main. |
| No top nomination | 1 | scr1 has only a short altered SHL excerpt. |
| No applicable processor terms | 1 | e603_hbird has an academic-use notice without complete defined terms. |

These are evidence limits, not permission to substitute a standard identifier
or to copy the audit label. No general fuzzy matcher, body-only GNU election,
compound role flattening or additional local ID is justified by this review.
