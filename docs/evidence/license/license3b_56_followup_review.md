# Second review of the remaining LICENSE-3B differences

Date: 2026-12-10. This is a post-acceptance, affected-row review of the **56**
supported-reference differences in `docs/license3b_dispositions.csv` at
`d20d440`. The original one-time 202-config collection and its source-identity
proof remain pinned. The LLM-assisted audit reference is treated as a claim to
test against the configured checkout, not as ground truth. The three existing
text, scope and reference class reports were checked against the current
56-row set, with exact source paths and SHA-256 values as cited there. No full
collection or simulator run was made.

## Two complete documents safely recognized

| Config | Source evidence | Independent comparison and guard |
| --- | --- | --- |
| `RudolV` | Root `LICENSE` SHA-256 `0506ba997b7ccd99da3906884b441fa4f34517a262ec97746b668c9f9364f14f`; source HEAD `a0817dc11c2964279b28472a8e4344e6211c569a` | Its complete ISC text differs from the already reviewed ISC variant only in copyright holder/year. README names ISC. The exact document is pinned; a changed permission clause fails closed. |
| `riscv-hls` | Root `LICENSE` SHA-256 `8c349f80764d0648e645f41ef23772a70c995a0924b5235f735f4a3d09df127c`; source HEAD `c2d40eb8ff6899b70f81cbb67690039c932a2c42` | Its complete EPL-2.0 text, including Exhibit A, differs from pinned SPDX v3.27.0 text SHA-256 `61616a4066701bc7888ad910de1633dbc55eb4d4d30d930feef55afb9492e33c` only by quote and dash glyphs. Exhibit A is an unfilled form and says its inclusion alone does not grant secondary-license terms. An altered grant is rejected. |

Commit `f413a30` adds only whole-document exact references and focused
mutation/provenance tests. The two-key result
`docs/license3b_56_followup_targeted.json` has SHA-256
`6a04439d5a839c86b0b04be1b74d6ecce4b92a1a776f8e2e77ab1b66464de67e`;
both configurations now select the independently supported ID. The complete
static License suite passed **306/306**. The [SPDX EPL-2.0 text](https://spdx.org/licenses/EPL-2.0)
and fixed [`license-list-data/v3.27.0` release](https://github.com/spdx/license-list-data/tree/v3.27.0/text)
are the external reference sources.

## Disposition of the other 54

The merged affected-row record is now **119/173** supported-reference main
agreements, with **54** differences: 53 unresolved mains and one selected
expression that conflicts with the audit. These are agreement counts, not
legal accuracy. The remaining categories are:

| Category | Rows | Why no main-ID correction was made |
| --- | ---: | --- |
| README notice unresolved | 14 | Six Risco-family rows explicitly separate hardware CERN, software MIT and documentation CC BY-SA in three peer root documents. A correct change needs verified texts, exact link/role attribution and a role-aware main/other evidence contract. Other notices have stale scope, custom terms or unproved version elections. |
| Complete text not safely verified | 9 | GPL/LGPL body-only references cannot elect a version; Ridecore and black-parrot modify protected parties or other operative terms; cva6 and mriscv have mixed peer or nearer documents. The Fede997 project notice explicitly elects GPL-3.0-or-later but is a short notice, not a complete GPL body; adding it to the full-text verifier would misstate the evidence type. |
| GPL version election | 9 | The common GPLv3 body is byte-identical across `-only` and `-or-later` uses. Audit bare `GPL-3.0` does not establish either election. |
| Other/ambiguous raw nomination | 5 | GPL/commercial offers or separate BSD/Apache documents do not establish the audited `OR`/`AND` expressions or GNU election. |
| No complete applicable processor document | 4 | Two cited Apache headers are on selected RTL, but the current adapter only promotes exact SPDX declarations or complete documents. NaxRiscv cites a Scala generator and e603 cites a bespoke academic restriction. This category does not mean there is no processor evidence. |
| Nearer component terms | 4 | FemtoRV's nearer `FemtoRV/LICENSE.md` has placeholder/changed liability text and blocks the recognized root BSD document from becoming main. |
| Modified Sodor terms | 4 | Shared Regents warranty/liability paragraphs differ substantively from standard BSD-3-Clause. |
| No raw nomination | 3 | ORCA custom governing-law terms, Sargantana's compound exception expression and scr1's short SHL excerpt need separate attribution or exact term review. |
| Same-tier mixed documents | 1 | Rift2Core has Apache and an unresolved Anti-996 draft at the same tier; an audited `AND` is not proved. |
| Explicit expression/reference disagreement | 1 | `airisc_core_complex` top source declares `Apache-2.0 WITH SHL-2.1`; audit bare `SHL-2.1` omits Apache and is not a standalone SPDX license. |

The audit is also incomplete or wrong for source-backed cases still counted as
unresolved: `Sargantana` and `Vicuna` have configured top-source declarations
of `Apache-2.0 WITH SHL-2.1`, while the audit records bare `SHL-2.1`.
Their current HDL attribution is unresolved, so this review does not promote
an Inspector main. `dv-cpu-rv` README explicitly allows GPL version 3 **or any
later version**, making audit bare `GPL-3.0` underspecified. `cva5` README
assigns SHL-2.1 to CVA5 and notes Apache contributions, so the audit's root
Apache document is not proof of a whole-processor Apache main. A direct
current-code probe can infer Apache from that root; this is **not** accepted
as a reference-validated correction, and no cva5 row was merged. These
attribution questions require their own supported evidence policy or HDL
resolution; matching an audit shorthand would be unsafe.

The accepted LICENSE-3B comparison gate and frozen 21-gate denominator are
unchanged. The 28 audit `no_license_identified` rows remain a separate
denominator from the supported-reference agreement count.
