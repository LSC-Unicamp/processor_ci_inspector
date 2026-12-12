# Finite local LicenseRef definitions

Date: 2026-12-11. `main_license` may contain one of the eleven main-eligible
local identifiers below when the exact complete project document and its
processor applicability checks pass. Three further identifiers are
**inventory-only**: they describe exact peer documents but cannot become a
processor main while the same-tier relationship remains unresolved. These are
**local references to the bundled text**, not entries
on the SPDX License List and not assertions that the text is equivalent to a
standard license. This follows the [SPDX LicenseRef form](https://spdx.github.io/spdx-spec/v3.0/annexes/SPDX-license-expressions/):
an exporter making an SPDX document must carry the associated extracted text
from the listed packaged file. The normal strict SPDX declaration parser still
rejects unknown `LicenseRef-*` strings; this registry is the only supported
custom-text path.

| Local identifier | Complete reference text and SHA-256 | Required applicability |
| --- | --- | --- |
| `LicenseRef-VectorBlox-ORCA` | `src/license_local_reference/orca-license.txt.gz`; `5a0b85689fe2cf576bebafc18bcba4f8b1a19d61aff1bd84785f7db8a7a12401` | Exact sole scoped root `LICENSE.txt`, which titles itself VectorBlox ORCA and says it is part of ORCA; uniquely resolved configured top `ip/orca/hdl/orca.vhd`. Other third-party source licenses remain separate inventory evidence. |
| `LicenseRef-RoaLogic-NonCommercial` | `src/license_local_reference/rv12-license.md.gz`; `46affa5896f09407e9c175d375da96ce4b7ca2c504a63a316087a3077eebd478` | Exact sole scoped root `LICENSE.md`; exact root README `rv12-readme.md.gz` SHA-256 `fac8233b9c8b7ff5c548e0e073a854e5f1f93c66ac2e2f34e2d45f7aec550ac0` explicitly links that document; uniquely resolved configured top `rtl/verilog/core/riscv_core.sv`. The document has its own noncommercial terms and is not mapped to an SPDX standard. |
| `LicenseRef-Simodense-1.0` | `src/license_local_reference/simodense-license.md.gz`; `036205c5a52dfc32952f6db40c74972981879c1628f39379a471ba42086b48ea` | Exact sole scoped root `LICENSE.md`, self-titled Simodense Software License v1.0; exact root README `simodense-readme.md.gz` SHA-256 `f03a15aa08629a5774bbe5b10a795cd9903582c3aa3ccaf616afbfb011cde00e` applies it to project source code except outside benchmark projects; every configured original/simulation source must lie under `FPGA_Implementation_AXI_peripheral/`. Its unresolved HDL top is not claimed to be uniquely identified. |
| `LicenseRef-Sodor-Regents-Terms` | `src/license_local_reference/sodor-regents-license.txt.gz`; `60d5d1530a4b0336dd5e968ce06a84b587e3d0b99789892c1f13ab68485acd5f` | Exact sole scoped root `LICENSE`, self-titled “Sodor licence terms”; configured detected Scala (Chisel) original-source job for `Core`, with 17, 18 or 20 authored `src/` paths. Its two Regents warranty/liability paragraphs differ from BSD-3-Clause and are retained verbatim. |
| `LicenseRef-BlackParrot-UW-Terms` | `src/license_local_reference/black-parrot-uw-license.txt.gz`; `b0ace3b667b34d741066fbf836b7ddaaccf0240fe469a986e580163ea014e69b` | Exact sole scoped root `LICENSE`; uniquely resolved configured `bp_top/src/v/bp_unicore.sv`. Its University of Washington liability protection differs from BSD-3-Clause and is retained verbatim. |
| `LicenseRef-FemtoRV-Component-Text` | `src/license_local_reference/femtorv-component-license.md.gz`; `4caeba424dffe90d86ffa92e9c232a82143181f304f2b48281ea2ff544fea9f7` | Exact sole nearer `FemtoRV/LICENSE.md`; one uniquely resolved configured `FemtoRV/RTL/PROCESSOR/femtorv32_{electron,gracilis,petitbateau,quark}.v` top. Its liability clause and literal `<copyright holder>` placeholders are preserved verbatim. This identifies the component's actual document bytes, **not** completed placeholders or BSD-3-Clause equivalence. The exact root BSD text remains separate `other_licenses` evidence. |
| `LicenseRef-Ultraembedded-Unfilled-Text` | `src/license_local_reference/ultraembedded-unfilled-license.txt.gz`; `cfe3e4243d5479542e6ab09128f119585c60aea378f030681ce50f8546c01aa4` | Exact sole root `LICENSE`; uniquely resolved `core/riscv/riscv_core.v` top among 16 configured Verilog sources under `core/riscv/`. The third endorsement condition contains a literal `{organization}` placeholder. This identifies the actual document bytes, **not** a filled organization or BSD-3-Clause equivalence. |
| `LicenseRef-Risco-Project-CERN-Text` | `src/license_local_reference/risco-cern-project-license.txt.gz`; `548ac8343222ee991a06eeabfee0a1010a9bb229343c061819a319f98743090f` | Exact root `LICENSE` for the six pinned Baby/Risco/Grande processor configurations. Each exact README assigns that document to the hardware project, separate `LICENSE-MIT` to software and `LICENSE-CC` to documentation. The selected top is uniquely resolved under `src/core/` or `rtl/core/`; the source count, both optional Portuguese notices and all three document hashes are checked. The CERN text differs from the published standard text, so its local ID is deliberately **not** `CERN-OHL-P-2.0`. The MIT and CC IDs in `other_licenses` are README declarations; their source documents are pinned but are not asserted to be byte-equivalent to the published texts. |
| `LicenseRef-Minerva-Project-Text` | `src/license_local_reference/minerva-license.txt.gz`; `1228141371f2695eaa231af17002f5ca9a310b6b46a2bbf18684523d352d2e28` | Exact sole root `LICENSE.txt` and exact README SHA-256 `3f5cdf12d83ef57bcd0dbaada559bce102c21e2b62279862b75c913bdd022235`, which applies that document to Minerva. The generated `minerva_cpu` job must have 23 distinct authored Python sources under `minerva/`, one `minerva_cpu.v` simulation output, and detected Python (Amaranth) framework evidence. The document includes a contribution and “otherwise noted” paragraph beyond its two redistribution conditions, so this ID preserves its actual terms without asserting BSD-2-Clause text equivalence. |
| `LicenseRef-Ridecore-Combined-Text` | `src/license_local_reference/ridecore-license.txt.gz`; `dc46ff253f0314ab6159675814356a350c6dba4fd96da2793bd0df661e9f4fa3` | Exact sole root `LICENSE` for the uniquely resolved `src/fpga/pipeline.v` processor top among 39 configured Verilog sources under `src/fpga/`. The document has an author-based three-condition grant followed by a distinct Regents grant and disclaimer. The local ID names those complete bytes without equating them to BSD-3-Clause or imposing an `AND`/`OR` interpretation. |
| `LicenseRef-MRiscv-Component-Combined-Text` | `src/license_local_reference/mriscvcore-license.txt.gz`; `2067f0e0da8ff4f124a9b7709587ccadaae5236ffccb2fb099178cd5c9f38a16` | Exact sole nearer `mriscvcore/LICENSE` for the uniquely resolved `mriscvcore/mriscvcore.v` top among nine configured component Verilog sources. The component file combines an MIT grant with Regents clauses, so it is kept as one exact local text rather than labeled MIT. The different root `LICENSE` remains repository evidence. The pinned `IRQ.v` comment-byte decoder permits top discovery only for SHA-256 `94971fe6628aa5e8ff6f8ad7894deee35f837ac768f9978ff5cc47ed3007d136`. |
| `LicenseRef-Rocket-Berkeley-Text` | `src/license_local_reference/rocket-berkeley-terms.txt.gz`; `54349a017a8a0876fcc5ef281fc37aedbf5a008158395eaad0f589ade7f019cc` | Inventory-only exact `rocket-chip/LICENSE.Berkeley`. Its Regents disclaimer/maintenance terms differ from standard BSD-3-Clause. The selected Rocket source points to this and `LICENSE.SiFive`, with a separate JTAG document; no main expression is elected. |
| `LicenseRef-Rocket-Jtag-Text` | `src/license_local_reference/rocket-jtag-terms.txt.gz`; `8d0cdcf66ae00aefe3b2f4d48798bca923651cb1ad297ff007b16cfab122ec00` | Inventory-only exact `rocket-chip/LICENSE.jtag` for a distinct component; it is not a processor-main attribution. |
| `LicenseRef-Rift-Anti996-Draft-Text` | `src/license_local_reference/rift-anti996-draft.txt.gz`; `678f1db8ad3b1eaa3bfd78bbaff27c4245aaa7f52e49828821e98f61a56f262e` | Inventory-only exact `Rift2Core/LICENSE.NPL`, titled Anti 996 License Version 1.0 (Draft). It is a peer of root `LICENSE.Apache`; the README badges do not establish a unique main or the audit's `AND` expression. |

The full source document bytes are bundled as deterministic gzip files under `src/license_local_reference/`; `gzip -dc` reconstructs the exact source text, including its original whitespace.
The detector verifies each packaged SHA and exact checkout bytes before
recording its local ID. For a selected main, `license_evidence.local_references`
gives the ID, text SHA, packaged path and checkout document path. A changed
term, peer or nearer document, changed applicability README, nonmatching
configured scope or invalid top SPDX tag leaves the main unresolved. No fuzzy
normalization, arbitrary custom text, or compound `LicenseRef` expression is
accepted. `other_licenses` can inventory an exact local document separately
from a stronger top declaration, with the same definition in evidence.

The first three audit names were checked against complete project documents
and selected-source scope; the modified and combined BSD-like texts deliberately get
different local identifiers from the audit's BSD-3-Clause labels. The Risco
role pin retains a distinct CERN project text and separate software/documentation
declarations. Audit labels
were not used as proof. This contract defines **identifiers for exact texts**, not a legal
opinion about compliance, sublicensing, or all third-party material in the
checkout. `scan_complete=false` remains possible when unrelated inventory
files are unreadable or outside a resource limit.
