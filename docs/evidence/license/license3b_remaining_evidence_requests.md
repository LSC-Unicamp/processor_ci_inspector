# Evidence needed to resolve the 17 null License mains

Date: 2026-12-11. These are the 17 supported-audit rows whose current
`main_license` is null. Full configuration names, source HEADs, current
statuses and reference labels are pinned in `docs/license3b_dispositions.csv`.
The generated audit label alone is not proof. A proposed declaration must be
shown to apply to the configured processor at that source revision, or its
later retroactive applicability must be established independently. The
existing License plan §4.4 requires a project election for GNU only/or-later,
complete terms for custom references, and explicit applicability for a
compound expression.

| Configurations | Evidence needed for a main selection |
| --- | --- |
| AUK-V-Aethia, SprintRV, arRISCado, phoeniX, riscv-proc, riscv-processor, Stardusten_riscv | A project or processor-source declaration electing the applicable GPL version and `-only` or `-or-later`, tied to the pinned revision. The versioned GPL body alone is insufficient. |
| Fuxi | A processor/project GPL election beyond the README's “License GPLv3” shorthand. Its configured `generated/Fuxi.v` is not present in the pinned tree; a generated copy would also need provenance to the pinned authored sources. |
| ritter-soc | A processor/project GPL election. The configured `project/al_ip/gowin_cells_behav.v` is unavailable, so a claim covering that dependency needs its prepared bytes and scope. |
| simple_riscv_cpu | An applicable LGPL version election; its LGPLv3 body does not select `-only` or `-or-later`. |
| nucleusrv | An applicable GPL version election **and** a scope explanation for the selected Apache-2.0 `AluControl.scala` component versus the root GPLv3 body. The configured `generated/Core.v` is unavailable. |
| PulseRain_RISCV_MCU | An explicit GPLv3 only/or-later election and the actual commercial terms or an authoritative statement establishing how the two alternatives apply to this processor. The root notice offers both but does not supply the commercial agreement. |
| Rift2Core | An applicable project or processor statement that resolves whether root Apache and Anti 996 draft documents are alternatives, conjunctive terms, or different scopes. Two README badges do not establish the audit's `AND`. |
| riscv-boom | A processor-scope statement resolving the relationship between the selected source's BSD and SiFive Apache references. Their exact documents are already inventoried. |
| rocket-chip | A processor-scope statement resolving Berkeley and SiFive references on the selected Rocket source, with the JTAG component kept separate. Their exact documents are already inventoried. |
| cva5 | A processor-scope statement reconciling the project README's Solderpad 2.1 claim with the configured top source's Apache-2.0 header and root Apache document. |
| e603_hbird | Complete applicable academic-use terms or an authoritative processor license document; the pinned README restriction alone is not a complete grant. A full-text keyword pass over the eight configured RTL files found no embedded license/grant statement, and bundled SDK Apache/MIT texts belong to other components. |

Current review evidence is in `docs/license3b_gnu_election_recheck.md`,
`docs/license3b_non_gnu_remaining_recheck.md`,
`docs/license3b_peer_documents_review.md` and
`docs/license3b_remaining_17_review.md`. No audit label is silently copied,
no `LicenseRef` is created from incomplete terms, and no `AND`/`OR` relation
is guessed. The user chose to keep unknown mains null under the current
policy (`docs/license3b_unresolved_policy_decision.md`); their present
unrecognized or ambiguous statuses are the supported result. This list is a
request for future source evidence, not an open implementation gate.
