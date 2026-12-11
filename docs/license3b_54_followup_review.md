# Review of the 54 remaining License comparison differences

Date: 2026-12-11. This follows the source-pinned 56-row review and starts from
**119/173** agreements with the independent audit and **54** differing
supported rows. The audit's LLM-assisted labels are comparison claims, not
ground truth. The fixed LICENSE-3B gate remains accepted; this review changes
four affected rows without repeating the 202-row collection or changing the
21-gate denominator.

## Four source-backed selections

| Configuration | Applicable pinned source | Reviewed decision |
| --- | --- | --- |
| `Fede997_RISCV-PROCESSOR` | Root `LICENSE.md`, SHA-256 `2294df7aba11688eb7dc78d89f0991c3a936344bd5080877a21f2b9753d45036` | Exact project notice names this processor and elects GPL version 3 **or later**. It is notice evidence, not a complete GPL license body. A peer or nearer document, or changed election, blocks the route. |
| `dv-cpu-rv` | Root `README.md` SHA-256 `efde88e16d5c1ac4c598fa6cf2810afea73049076810a1bfa5832fabdbfa78b1`; root GPLv3 `LICENSE` SHA-256 `3972dc9744f6499f0f9b2dbf76696f2ae7ad8af9b23dde66d6af86c9dfb36986` | README explicitly elects version 3 **or any later version** for the repository. The GPL body alone cannot elect that suffix. The audit's bare `GPL-3.0` is underspecified, so this remains a **reference disagreement** although the new main is source-backed. |
| `SuperScalar-RISCV-CPU` | Unique selected `rtl/ssrv_top.v`, SHA-256 `eb0330906cfa72240e46643021c3bc655315b20fa7c1baed7475bb5607d01d63` | Complete Apache-2.0 source boilerplate in its leading comment, including permission restriction, warranty disclaimer and limitations reference. Other simulator licenses do not vote for the selected top. |
| `starsea_riscv` | Unique selected `rtl/core/starsea_core.v`, SHA-256 `cb68a69042dfa5fbc8f4842f28972612266194a7388680d468d51c699444587d` | Same complete Apache-2.0 source boilerplate. Nested test-suite GPL files do not establish a different main for the selected top. |

Commit `6616d50` keeps the GNU project notices in a separate exact-byte
reference tier; it does not insert them into the full-text verifier or infer
an `-only`/`-or-later` election from GNU license-body text. The Apache source
route accepts the complete [Apache 2.0 source notice](https://www.apache.org/licenses/LICENSE-2.0.html)
only in one HDL-resolved top's bounded leading C-style header. Changed grants,
warranty text, appended restrictions, incomplete headers, invalid SPDX tags,
different scope and changed GNU project elections have focused fail-closed
tests. The full static License suite passed **319/319**.

`docs/license3b_54_followup_targeted.json` records the four-key-only rerun.
It pins source/config revisions, the Inspector code revision `6616d50`, the
selected method/status, old types, audit reference and zero evaluation errors.
All four previously unresolved mains are now selected. The merged CSV has
**122/173** audit-reference agreements and **51** differences: 49 unresolved
mains and two selected-expression disagreements (`airisc_core_complex` and
`dv-cpu-rv`). This is reference agreement, not legal accuracy. The
`starsea_riscv` checkout's broader scan remains incomplete, recorded as such;
the selected top source itself was available and verified.

## Review of the other 50 original rows

The existing `license3b_56_followup_review.md` and three pinned class reports
assign every prior row to a text, scope or reference class. Those reports were
rechecked for this 54-row subset. The four promoted rows above are the only
new selections supported by the current main/other contract and exact source
evidence. The remaining 50 original rows retain these boundaries:

| Prior class | Original rows | Disposition in this review |
| --- | ---: | --- |
| README notice unresolved | 14 | `dv-cpu-rv` gains its explicit election. Six Risco-family rows stay unresolved: READMEs assign CERN to processor hardware, MIT to software and CC to documentation, but the repository CERN and CC copies alter their published text; exact full-text promotion or flattening these roles would be unsafe. The remaining notices have unresolved scope or election. |
| Complete text not safely verified | 9 | Fede997 gains a separate exact notice selection. Black Parrot changes a disclaimer's protected parties; Ridecore and other altered documents stay unresolved. GNU body-only cases cannot elect a suffix. |
| GPL version election | 9 | The shared GPLv3 body cannot distinguish `-only` from `-or-later`; no body-only alias was added. |
| Other/ambiguous raw nomination | 5 | Separate commercial/GPL or BSD/Apache offers do not prove the audited Boolean expression. |
| No complete applicable processor document | 4 | The two unique Apache top notices above now select Apache. Nax's generated top was absent; e603 has custom academic terms. |
| Nearer component terms | 4 | FemtoRV's changed component document still blocks the root BSD text. |
| Modified Sodor terms | 4 | The Regents warranty/liability paragraphs remain substantively different. |
| No raw nomination | 3 | ORCA, Sargantana and scr1 still need independent scope/term resolution. Sargantana and Vicuna's top-source compound expressions also show that the audit's bare SHL exception shorthand can be wrong, but their current HDL attribution does not support a main promotion. |
| Same-tier mixed documents | 1 | Rift2Core's unresolved Anti-996 document still conflicts with same-tier Apache. |
| Selected expression/reference disagreement | 1 | `airisc_core_complex` still declares `Apache-2.0 WITH SHL-2.1`; the audit's bare `SHL-2.1` omits Apache. |

The original counts sum to 54. The affected-row CSV records three newly
matching mains and the new, source-explained `dv-cpu-rv` disagreement. No
general fuzzy matching, ownership inference, legal conclusion or HDL result
is claimed.
