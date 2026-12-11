# Review of the 48 remaining License comparison differences

Date: 2026-12-11. This is a post-acceptance review of the **48** differing
supported-reference rows in `docs/license3b_dispositions.csv` at `769f7fc`.
The original 202-config collection and frozen 21-gate denominator remain
unchanged. The LLM-assisted audit is a claim checked against source evidence,
not ground truth.

## Three source-backed main selections

| Config | Pinned evidence and decision | Limit |
| --- | --- | --- |
| `OpenPiton_Ariane` | Current HDL discovery uniquely resolves `piton/design/chip/tile/ariane/core/ariane.sv` (source SHA-256 `71a319f20fa31dd00d78f2d357331cd8ea2229ebc2e9e23636733abb88de8704`). Its complete leading SHL-0.51 notice names the license, URL, use restriction, AS-IS disclaimer and limitations. The instantiated `cva6.sv` has the same 675-byte notice prefix. The selected main is `SHL-0.51` (`detected`). | Peer Berkeley/SiFive documents remain separate evidence; broader repository inventory is incomplete. The exact top notice is not a claim that every dependency uses SHL. |
| `super-riscv` | Current HDL discovery uniquely resolves `rtl/super_riscv.sv` (SHA-256 `c0b8c88f0352615563a98b59fe5392395385b446fe0ea11cbdb9ec679e36a4c3`). Its complete leading project notice explicitly elects GPL version 3 **or later**; all 13 configured RTL sources carry the same election. The selected main is `GPL-3.0-or-later` (`detected`). | The identical GPLv3 body alone does not elect `-or-later`; the top notice does. No commercial alternative is inferred. |
| `NaxRiscv` | HDL discovery identifies an authored SpinalHDL source framework. The configured generator entrypoint `src/main/scala/naxriscv/Gen.scala` (SHA-256 `23507030298d897b6277071363d1666e0442388a4dca78e39b41eec5a1cef051`) declares SPDX MIT. Of 124 configured authored Scala sources, 110 declare MIT, 14 are untagged, and none has a conflicting/invalid/unreadable declaration. With no scoped license document, the selected main is **inferred** `MIT` from authored sources. | Generated `NaxRiscv.v` is missing; this does not claim a declaration on the generated output or that the 14 untagged files explicitly say MIT. `scan_complete=false` remains recorded. |

Commit `6fed916` adds two exact, complete top-notice signatures and a bounded
authored-source inference. The signatures compare every leading comment
fragment before code, so a changed grant, election, URL, disclaimer or added
restriction fails closed. Source notice fixtures pin their exact leading
bytes; an invalid/conflicting top SPDX tag and non-unique top fail. The Nax
route requires the original-source framework role, entrypoint, 124 distinct
same-component paths, exactly 110 MIT declarations, no conflicting/invalid or
unreadable header, and no peer/nearer scoped license document. Missing sources
or changed manifest counts fail closed. The full static License suite passed
**343/343**.

`docs/license3b_48_followup_targeted.json` records only the three affected
keys at Inspector commit `6fed916`, with pinned source/config revisions, old
and new results and zero evaluation errors. Five independent controls
(`ibex`, `VexRiscv`, `cv32e40x`, `neorv32`, `Croc`) retained their previous
main IDs in `docs/license3b_48_control_targeted.json`. Three new selections match
the audit, bringing merged reference agreement to **128/173** with **45**
differences: 43 unresolved mains and two source-backed expressions that
disagree with the audit. This is reference agreement, not legal accuracy.

## Disposition of the other 45

The earlier text, scope and reference class reports and the 51-row follow-up
were checked against the current set. All remaining row names and categories
are retained in the merged CSV:

| Class | Rows | Remaining limit |
| --- | ---: | --- |
| README notice unresolved | 10 | Six Risco-family configurations distinguish CERN hardware, MIT software and CC documentation, but the repository CERN/CC copies alter published terms. Fuxi lacks GPL election; Vicuna's top attribution is unresolved; cva5's README assigns SHL to the processor despite the audit's Apache root citation; minerva adds terms. |
| GPL reference election unresolved | 9 | AUK-V-Aethia, NOEL-V, SprintRV, arRISCado, nucleusrv, phoeniX, riscv-proc, riscv-processor and ritter-soc: a shared GPLv3 body or generic version notice cannot elect `-only` versus `-or-later`. NOEL-V's configured dependency headers also include GPL 2 or later, not the audited bare GPL 3. |
| Complete text unverified or altered | 8 | ReonV, Ridecore, Stardusten_riscv, black-parrot, cva6, mriscv, riscv and simple_riscv_cpu retain election, mixed-scope or changed operative-party/term limits. |
| Other or ambiguous raw nomination | 4 | PulseRain has GPL/commercial terms without a defined full expression. Vroom has GPL3-or-later on `rv/chip.sv` and 32 other configured RTL headers, but HDL top attribution is unresolved under its generated job and imported UART modules declare LGPL; this review does not collapse the dual offer. Rocket/BOOM's separate BSD and Apache documents do not prove `AND`. |
| Nearer component terms | 4 | Four FemtoRV configurations retain changed component liability terms that block the root BSD document. |
| Modified Sodor terms | 4 | Four Sodor variants share altered Regents warranty/liability paragraphs. |
| No raw nomination | 2 | Sargantana's `Apache-2.0 WITH SHL-2.1` top declaration lacks current top attribution; scr1 has a short, altered SHL excerpt. |
| No applicable processor evidence | 1 | e603_hbird has an academic-use notice, without complete defined license terms. |
| Same-tier mixed documents | 1 | Rift2Core's Apache document and Anti-996 draft do not prove the audited `AND`. |
| Selected expression/reference disagreement | 1 | airisc_core_complex explicitly declares `Apache-2.0 WITH SHL-2.1`; bare audit `SHL-2.1` omits Apache. |
| Selected GNU election/reference disagreement | 1 | dv-cpu-rv explicitly elects `GPL-3.0-or-later`; bare audit `GPL-3.0` is underspecified. |

Counts total 45. No full collection, simulation, general fuzzy matcher,
arbitrary custom reference or unsupported GNU body election was added.
