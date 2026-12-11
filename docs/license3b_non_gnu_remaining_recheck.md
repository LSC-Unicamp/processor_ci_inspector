# Six non-GNU unresolved mains: current pinned evidence

Date: 2026-12-11. `docs/license3b_non_gnu_remaining_recheck.json` reruns only
these six published configurations at their saved checkout HEADs/config
hashes. All six evaluations completed without errors; no main was selected.
The result is source evidence, not an adoption of the survey's generated
compound expressions.

| Config | Current status and evidence | Missing basis for a unique main |
| --- | --- | --- |
| PulseRain_RISCV_MCU | `unrecognized_scoped_documents`; root `LICENSE` offers GPLv3 or a separate commercial license. | Commercial terms are unavailable and the wording does not elect GPL `-only` versus `-or-later`. |
| Rift2Core | `conflicting_scoped_documents`; exact Apache and Anti 996 draft root documents, with an README badge for each. | Badges and peer documents do not establish the survey's `AND` relationship. |
| cva5 | `pinned_project_notice_conflict`; root Apache text and selected-source Apache notice coexist with a README stating project Solderpad 2.1 and some Apache contributions. | No source-backed rule shows that one of these applies as the whole processor main. |
| e603_hbird | `pinned_restricted_readme_notice`; exact root README SHA-256 `40795070b322062dd83184d23fd67457de8d2d19b849d259144ab9417897f5b7` explicitly limits E603 to academic/educational use and requires a separate commercial license for commercial use. | No complete applicable processor terms or supported local text ID are present. |
| riscv-boom | `conflicting_scoped_documents`; selected source points to exact root BSD-3-Clause and SiFive Apache-2.0 documents. | The source does not say whether the two texts form an SPDX `AND` or another scoped relationship. |
| rocket-chip | `conflicting_scoped_documents`; selected source points to SiFive Apache and Berkeley custom terms, with distinct JTAG terms also inventoried. | Two source references and a third component document do not prove the survey's standard `BSD-3-Clause AND Apache-2.0` expression. |

`d06daae` corrects the E603 result from `undetected` to `unrecognized`
without inventing `LicenseRef-Nuclei-Academic` or a complete legal grant. The
pin requires checkout HEAD `b246aaa5343b195c0e73ab0776871a3a60b29e0d`,
uniquely resolved `design/core/e603_core_rams.v` (SHA-256
`f9d784f21dedd00afad3b77ac087d4b618cae9b280c6e5b50dfc13cd907361f8`),
the exact three-source simulation profile and README bytes. Changed notice,
source profile, revision or selected top does not inherit the pin. The focused
E603/CVA5/CVA6 checks passed **8/8**; the bundled E603 fixture has SHA-256
`33747593cb8a25eab411472805ecf2cb7dbe496f7082a979722dd6aa6456b11a`.

The pinned E603 flat config lists eight actual RTL files (three in
`sim_files`). A complete-text keyword pass across all eight found no
`license`, `licence`, `permission`, `redistribute`, `commercial`, `academic`,
`educational` or `SPDX` token in those files; the configured top and SoC
source headers carry Nuclei copyright lines only. This is a bounded absence
of an embedded grant in the configured RTL, not a claim about every repository
file. SDK Apache/MIT documents remain component evidence and cannot replace
the missing E603 processor terms.

The eleven GNU cases are covered separately by
`docs/license3b_gnu_election_recheck.md`. The fixed 17 unresolved mains and
130/173 raw audit-reference agreement remain unchanged. No full 202-config
collection or simulator was run.
