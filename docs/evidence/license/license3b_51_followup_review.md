# Review of the 51 remaining License comparison differences

Date: 2026-12-11. This starts from the merged **122/173** audit-reference
agreement and **51** differing supported rows recorded after the 54-row
review. The original one-time 202-config collection and the frozen 21-gate
denominator are unchanged. The LLM-assisted audit is a fallible comparison
reference; every promotion below uses source text and scope evidence.

## Three complete, defined local licenses

| Config | Source-backed result | Why it is safe within this contract |
| --- | --- | --- |
| `ORCA` | `LicenseRef-VectorBlox-ORCA` | The sole scoped root `LICENSE.txt`, SHA-256 `5a0b85689fe2cf576bebafc18bcba4f8b1a19d61aff1bd84785f7db8a7a12401`, is a complete self-titled VectorBlox ORCA agreement, including its British Columbia/Canada governing-law term. The uniquely resolved configured top is `ip/orca/hdl/orca.vhd`. It is deliberately **not** called BSD-3-Clause. |
| `RV12` | `LicenseRef-RoaLogic-NonCommercial` | Root `LICENSE.md`, SHA-256 `46affa5896f09407e9c175d375da96ce4b7ca2c504a63a316087a3077eebd478`, contains Roa Logic's complete noncommercial agreement. The exact root README, SHA-256 `fac8233b9c8b7ff5c548e0e073a854e5f1f93c66ac2e2f34e2d45f7aec550ac0`, links it as RV12's license; the configured `rtl/verilog/core/riscv_core.sv` top is uniquely resolved. |
| `simodense` | `LicenseRef-Simodense-1.0` | Root `LICENSE.md`, SHA-256 `036205c5a52dfc32952f6db40c74972981879c1628f39379a471ba42086b48ea`, self-titles the complete seven-clause Simodense Software License v1.0. The exact root README, SHA-256 `f03a15aa08629a5774bbe5b10a795cd9903582c3aa3ccaf616afbfb011cde00e`, applies it to project source code except benchmarks. All configured sources are under `FPGA_Implementation_AXI_peripheral/`; no unique HDL top is claimed. |

The deliberate [local reference contract](license_local_reference_contract.md)
defines these three identifiers by bundled exact texts and checkout paths.
These are `LicenseRef-*` identifiers, **not** SPDX License List IDs or
standard-license equivalences. The strict SPDX declaration parser continues
to reject arbitrary custom IDs. A changed operative clause, peer or nearer
license document, changed README, excluded benchmark source, or invalid top
SPDX declaration fails closed. The bundled full texts retain original bytes;
their deterministic gzip packaging avoids silently changing whitespace.

The static License suite passed **332/332**. The affected-key-only rerun
`docs/license3b_51_followup_targeted.json` pins Inspector commit `048914e`,
source/config revisions, old/new results and zero evaluation errors. All
three names now agree with the audit. ORCA and RV12 still have
`scan_complete=false` for broader repository inventory; their exact scoped
main documents and configured tops were available. The merged disposition is
now **125/173** audit-reference agreements and **48** differences: 46
unresolved mains and two selected-expression/reference disagreements.

## Disposition of all other 48 rows

The row-level status stays in `license3b_dispositions.csv`. The source-pinned
text, scope and reference class reports and the 54-row follow-up were checked
against the current 51-row subset. The remaining cases retain the following
finite decisions; none was made to match an audit label alone.

| Class | Rows | Configurations and reason no main was promoted |
| --- | ---: | --- |
| README notice unresolved | 11 | Baby-Risco-5; Fuxi; Grande-Risco-5 and its complete/max/min configs; OpenPiton_Ariane; Risco-5; Vicuna; cva5; minerva. The six Risco rows separate hardware/software/docs roles, while the repository CERN/CC texts alter the published terms. Fuxi lacks a GPL version election; minerva adds terms; cva5's README conflicts with the audit Apache claim. OpenPiton and Vicuna source declarations lack a uniquely resolved current top. |
| GPL reference election unresolved | 9 | AUK-V-Aethia, NOEL-V, SprintRV, arRISCado, nucleusrv, phoeniX, riscv-proc, riscv-processor and ritter-soc share a GPLv3 body. The body cannot elect `-only` or `-or-later`; generic GPLv3 notices do not settle it. |
| Complete text unverified or altered | 8 | ReonV, Ridecore, Stardusten_riscv, black-parrot, cva6, mriscv, riscv and simple_riscv_cpu. GNU/LGPL bodies lack version election; cva6/mriscv have mixed scope; BSD-like sources change protected parties, liability wording or placeholders. |
| Other or ambiguous raw nomination | 5 | PulseRain_RISCV_MCU, Vroom, riscv-boom, rocket-chip and super-riscv. GPL/commercial or separate BSD/Apache documents do not establish the audited Boolean expression or GNU election. |
| Nearer component terms | 4 | femtorv_electron, femtorv_gracilis, femtorv_petitbateau and femtorv_quark: changed component liability text blocks root BSD selection. |
| Modified Sodor terms | 4 | sodor_1stage, sodor_2stage, sodor_3stage and sodor_5stage share altered Regents warranty/liability paragraphs. |
| No applicable processor evidence | 2 | NaxRiscv's generated top is absent; e603_hbird has only an academic-use notice without a complete, defined local text. |
| No raw nomination | 2 | Sargantana's configured compound SHL expression lacks current top attribution; scr1 has only a short SHL-2.0 excerpt with modified terms. |
| Same-tier mixed documents | 1 | Rift2Core's Anti-996 draft and Apache document do not prove the audited `AND`. |
| Selected expression differs from audit | 1 | airisc_core_complex declares `Apache-2.0 WITH SHL-2.1`; bare audit `SHL-2.1` omits its base license. |
| Selected GNU election differs from audit | 1 | dv-cpu-rv explicitly elects `GPL-3.0-or-later`; bare audit `GPL-3.0` is underspecified. |

These counts total 48. They measure agreement with the historical audit,
not legal accuracy or a claim that every project has a single license. No
full 202-row collection, simulation, general fuzzy matcher, or arbitrary
custom-ID parser was run or added.
