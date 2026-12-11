# LICENSE-3B follow-up: safe cases among 66 differences

Date: 2026-12-10. This review follows the accepted one-time 202-config
comparison. Its denominator is the **66 supported-reference differences** in
`docs/license3b_dispositions.csv` at `3d998a2`. The LLM-assisted audit label is
a reference to check, not authority to change a detector result. The three
existing source-pinned class reviews cover all 66 rows; this follow-up
reviewed their remaining candidates against the configured sources and the
complete license text. The original 202-config collection was not rerun.

## Safe exact-document corrections

| Configurations | ID selected | Complete pinned document SHA-256 | Why this is a bounded correction |
| --- | --- | --- | --- |
| `KianV` | `ISC` | nearer `linux_socs/kianv_mc_rv32ima_sv32/LICENSE.md` `63c4cfb3a73aa3c8701e1689a58f75f702441759addc5820bee446ed56996ddf`; root `LICENSE.md` `011a25f63fc0f022ee38d374c9fb42c9c2a4b8e5af72f1b1db760d5428557edd` | The configured top lies below the nearer license. Both complete ISC grants, conditions and disclaimers retain the operative text; holder and year are filled. Root-only recognition did **not** select a main, as the targeted pre-correction run proved. |
| `nerv`, `yarvi` | `ISC` | `COPYING` `65a1427ddfbf2b2f7178d6b2f6c03baf45b74a3e47f177bff98f09acced02bf5`; `COPYING` `dc05e984faaca69cf63c1b58e280031782c2503cc0497f6f20d6d6a5e58f2a69` | Complete ISC text with filled owner/year and named author in the disclaimer; the permission and disclaimer clauses otherwise remain intact. |
| `riscv-mini` | `BSD-3-Clause` | `LICENSE` `1f00c0e1886b11ffb7f49d30243b97a9af91bea9785ec6a8f4c7c3e62380568c` | Complete three-condition BSD text; title, list markers and named Regents holder differ from the SPDX template, while the conditions and disclaimer are retained. |
| `mr1` | `Unlicense` | `LICENSE` `88d9b4eb60579c191ec391ca04c16130572d7eedc4a86daa58bf28c6e14c9bcd` | Complete text differs from pinned SPDX v3.27.0 `Unlicense` (`0bdebfeda07d45dada625ae1317c6f833186e798b171d0db640bcf32e92a8240`) only by a trailing slash in the informational URL. |
| `RISC-V-Pipelined-Processor` | `MIT` | `LICENSE` `a4acc3ee52bb65a3bb5839547b8fde41e26c3f72f4e870df6fc61a79633b6712` | Complete MIT text differs from the pinned SPDX template only by filled year and holder. The project README names MIT, although its `LICENSE.md` link is stale. The existing root `LICENSE` supplies the evidence. |
| `darkriscv`, `darkriscv_max`, `darkriscv_min` | `BSD-3-Clause` | `LICENSE` `3c44e0a14c097e8713e0796234c11bef79bd64a9dfc576c1eaf4a13c93638028` | Complete three-condition BSD text differs in heading, holder/year and list markers. Selected RTL headers and README agree. Separately licensed material is in unselected component directories. |
| `NutShell` | `MulanPSL-2.0` | `LICENSE` `a0cf0be66d636d29366981ffd632bf158edf409cd9f809b1d11ac6b80e052de3` | The complete bilingual Mulan PSL v2 terms and explicit NutShell application notice were compared with SPDX v3.27.0 `MulanPSL-2.0` (`eb7a1d713eb919b146787629e22e4c975cb701f529a65d4d7e0fcd417558bf1c`). Differences are Chinese spacing, filled attribution, list/quote presentation and a capitalized section reference. The installed candidate library gives no nomination, so only these two whole-document exact references are accepted by the narrow fallback. |

SPDX reference files were retrieved from the fixed
[`license-list-data/v3.27.0` text directory](https://github.com/spdx/license-list-data/tree/v3.27.0/text).
All project documents above are copies of the independently source-pinned
RV-Bench bytes. The verifier still ignores only whitespace runs and line
endings; it does not apply a fuzzy score or a general holder substitution.
Code and reference pin commit `4e518af` passed the focused checks. Focused tests verify every complete document's digest and selected ID, reject
changed operative terms, reject a changed NutShell project notice, and retain
nearer-component precedence. The affected-key-only comparison is saved in
`docs/license3b_remaining_safe_targeted.json` (SHA-256
`df38de1ecb942a4f69ca5044bf8f80b23e0d0b6477e4ac040b49ddbd9d8f2b46`): **10/10** configurations now
select the audited ID. These are source-text classification observations, not
a legal opinion about the projects.

## Remaining reference and coverage limits

The merged disposition is now **117/173** supported-reference agreements and
**56 differences**: 55 unresolved mains and one selected expression that
conflicts with the audit. The 28 audit `no_license_identified` rows still have
no main. The remaining 56 consist of 15 README notices, 10 strict-text
documents, nine GPL version-election cases, five ambiguous raw nominations,
four no-applicable-processor cases, four nearer FemtoRV component terms, four
modified Sodor terms, three no-raw-nomination documents, one same-tier mixed
document case and one explicit-expression disagreement.

The audit is demonstrably wrong for `airisc_core_complex`: its configured top
source declares `Apache-2.0 WITH SHL-2.1`; audit `SHL-2.1` is only the
exception, not the full expression. `Sargantana` also has that exact top-source
declaration, but its HDL resolution is `unresolved` and the License route
cannot currently attribute the configured top; its main remains unresolved.
No bare `SHL-2.1` promotion is warranted. GPL body-only files cannot elect
`-only` versus `-or-later`; modified disclaimers, custom terms, mixed project
roles and component conflicts remain unresolved. See the row-level CSV and
three class reviews for exact paths and SHA-256 evidence.

## Verification boundary

`tests/test_license3b_remaining_exact.py` passes 11 focused tests. The
complete `tests/test_license*.py` static License suite passes 303/303.
The targeted comparison evaluated only the ten named keys. The original
202-config collection remains pinned, and the frozen 21-gate denominator and
accepted LICENSE-3B comparison criterion are unchanged.
