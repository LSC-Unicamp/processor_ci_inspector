# Remaining 19 selected-main audit disagreements

Date: 2026-12-11. This is an affected-key-only static rerun of the 19
selected-main disagreements outside the seven explicit-declaration cases in
`docs/license3b_explicit_reference_adjudication.md`. The command used the
original `license_audit.csv` and current pinned RV-Bench tree:

```sh
python scripts/compare_license_only.py \
  --base /home/gabcro/Code/Processor_CI/RV-Bench \
  --audit /home/gabcro/Code/Processor_CI/license_audit.csv \
  --output docs/license3b_remaining_selected_19.json \
  --keys Baby-Risco-5 Grande-Risco-5 Grande-Risco-5_complete \
    Grande-Risco-5_max Grande-Risco-5_min Ridecore Risco-5 black-parrot \
    femtorv_electron femtorv_gracilis femtorv_petitbateau femtorv_quark \
    minerva mriscv riscv sodor_1stage sodor_2stage sodor_3stage sodor_5stage
```

All **19/19** evaluations completed without error, selected the same main
as the merged disposition and retained the pinned checkout HEAD. For each
row, the selected document's SHA-256 matches both the actual checkout file
and the decompressed packaged `LicenseRef` text. The eight distinct local
reference digests and applicability bounds are in
`docs/license_local_reference_contract.md`. Focused local-reference, role,
Minerva, Ridecore and MRiscv tests passed **45/45**.

| Rows | Audit label | Current exact-text selection | Why the audit label is not copied |
| --- | --- | --- | --- |
| Six Baby/Risco/Grande configurations | `CERN-OHL-P-2.0` | `LicenseRef-Risco-Project-CERN-Text` | Pinned README assigns the hardware project a distinct CERN text and assigns MIT/CC to software/documentation; the complete hardware text differs from the published standard. |
| Four FemtoRV configurations | `BSD-3-Clause` | `LicenseRef-FemtoRV-Component-Text` | The nearer component `LICENSE.md` has changed liability wording and literal owner placeholders; the root BSD text is separate inventory evidence. |
| Four Sodor configurations | `BSD-3-Clause` | `LicenseRef-Sodor-Regents-Terms` | The complete Regents warranty/liability paragraphs differ from the standard BSD-3-Clause text. |
| Ridecore | `BSD-3-Clause` | `LicenseRef-Ridecore-Combined-Text` | Its exact document combines an author-based three-condition grant with a separate Regents grant and disclaimer. |
| black-parrot | `BSD-3-Clause` | `LicenseRef-BlackParrot-UW-Terms` | Its exact liability term protects a different named party. |
| minerva | `BSD-2-Clause` | `LicenseRef-Minerva-Project-Text` | Its complete project document adds contribution and “otherwise noted” terms. |
| mriscv | `MIT` | `LicenseRef-MRiscv-Component-Combined-Text` | The nearer component file combines an MIT grant and Regents clauses. |
| riscv | `BSD-3-Clause` | `LicenseRef-Ultraembedded-Unfilled-Text` | The complete document retains a literal `{organization}` endorsement placeholder. |

The local IDs preserve exact source bytes and do not assert a legal
equivalence to the audit's standard IDs. They are selected only under their
existing source, scope and revision guards. The seven explicit-expression
and these 19 exact-text cases account for all **26** currently selected mains
that differ from generated audit labels. The other **17** raw differences
still have null mains. This does not change the original 173 supported audit
rows, raw 130/173 reference agreement, or accepted LICENSE-3B gate; no full
202-configuration collection or simulator was run.
