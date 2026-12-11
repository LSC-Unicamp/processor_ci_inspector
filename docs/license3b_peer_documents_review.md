# Three multi-document jobs: exact inventory without a main election

Date: 2026-12-11. The pinned `riscv-boom`, `rocket-chip` and `Rift2Core`
sources have multiple same-tier license documents. A document's presence and
text identity can be recorded without treating separate files as a unique
processor license or inventing the audit's compound expression.

| Job | Exact source documents reviewed | Current result |
| --- | --- | --- |
| riscv-boom | `LICENSE` SHA-256 `0dff9c3cc0950c7ae66a0d88eec0cee96a978d0bb3525a9cddc309fcd860b004`; `LICENSE.SiFive` SHA-256 `63b453c2c3f5e5d31007f55eaacc2b72e8b7a40e6ab33eae6972ba010fa7acc4` | `other_licenses` inventories BSD-3-Clause and Apache-2.0; main remains ambiguous. |
| rocket-chip | `LICENSE.Berkeley` SHA-256 `54349a017a8a0876fcc5ef281fc37aedbf5a008158395eaad0f589ade7f019cc`; same SiFive Apache text; `LICENSE.jtag` SHA-256 `8d0cdcf66ae00aefe3b2f4d48798bca923651cb1ad297ff007b16cfab122ec00` | Apache-2.0 and two exact inventory-only local texts are preserved; main remains ambiguous. |
| Rift2Core | Root `LICENSE.Apache` SHA-256 `1eb85fc97224598dad1852b5d6483bbcf0aa8608790dcc657a5a2a761ae9c8c6`; `LICENSE.NPL` SHA-256 `678f1db8ad3b1eaa3bfd78bbaff27c4245aaa7f52e49828821e98f61a56f262e` | Apache-2.0 and the exact Anti 996 draft text are preserved; main remains ambiguous. Vendor Rocket documents also appear in the repository-wide `other_licenses` inventory, with their own paths, and do not vote for Rift's main. |

The new riscv-boom BSD text differs from pinned SPDX BSD-3-Clause only in
title, year/holder and an “All rights reserved” line; every operative clause
matches after whitespace normalization. The shared SiFive Apache text differs
from pinned SPDX Apache-2.0 only in the appendix's completed owner/year
placeholder. Both are admitted only as exact complete-text variants.
Rocket's Berkeley and JTAG texts have distinct Regents terms; the Rift draft
has its own labor conditions. Those three texts receive exact local IDs only
in the inventory. Each packaged SHA is checked against source bytes.

`4c19e28` adds the exact references and substantive-mutation controls; the
focused affected modules passed **77/77**. The three-key-only
`docs/license3b_peer_documents_targeted.json` has zero evaluation errors,
records all three mains as ambiguous and keeps distinct document paths.
The raw audit comparison remains **130/173** agreement with **43** differences
(17 unresolved mains, 26 selected source-backed disagreements). No full
202-config collection or simulator was rerun.

The exact document bytes also occur in vendored trees. A hash scan of the
published `cores` tree found these five pinned documents in six configured
source folders: the three rows above plus `OpenPiton_Ariane`,
`SiFive_Freedom_E310` and `cva6`. The latter three were rerun in
`docs/license3b_peer_documents_controls.json`: their mains remain
SHL-0.51, Apache-2.0 and SHL-0.51 respectively, with zero evaluation errors.
Any new Rocket local IDs in `other_licenses` for SiFive's vendored tree are
repository inventory, not a new main attribution. No other configured source
folder contained one of the five exact document digests in the bounded
license-filename scan.
