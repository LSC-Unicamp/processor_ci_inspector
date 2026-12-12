# NOEL-V and ReonV top-source GPL election

Date: 2026-12-11. The two pinned GRLIB checkouts each have a full GPL v3
root body, which the independent audit called `GPL-3.0`. Their configured
processor tops instead carry an explicit notice electing GPL version 2 **or
any later version**. The selected source expression is therefore
`GPL-2.0-or-later`; the root GPL v3 body remains separate document evidence.
This is a source-attribution conclusion, not an assertion that all transitive
GRLIB material has one license.

| Job | Source HEAD | Configured top and exact SHA-256 | Comment-only decoder SHA-256 |
| --- | --- | --- | --- |
| NOEL-V | `46010c63148aa63d45051a8ed76abc0ff2af3e90` | `lib/gaisler/noelv/subsys/noelvcpu.vhd`, `78e78ad93528e1eafe0cb377a2c83d576e19e0f0cd01a6ea0a307fc98e589265` | `lib/gaisler/misc/charrom.vhd`, `7f531012f5bc58215ba1c896b70add03defa93c30e9daca1070e9997789195b5` |
| ReonV | `c529828eae1b134a5f8d462a8c73644e5e63eaef` | `lib/gaisler/leon3v3/leon3x.vhd`, `92a2733214d6d9a7891809ffc443ce748dcd0021d5017f240c0c17fbc277f987` | `lib/gaisler/misc/charrom.vhd`, `86deb2f3ede3cf0e3fa19b317c9857794a92c1f4bae6ce15d7bed1607a67ef55` |

Previously, HDL discovery stopped at `charrom.vhd`: its Latin-1 glyph names
occur after VHDL `--` comment markers. `4330d1c` allows only these two exact
whole-file hashes, verifies every non-ASCII byte is inside a comment, and
masks those comment bytes for top-declaration scanning. All other undecodable
sources remain unresolved. The GPL election is pinned to each complete top
source SHA; any changed term, competing top declaration or changed decoder
source fails closed. Four new fixture cases and the related HDL/top notice
suite passed **34/34**.

`docs/license3b_grlib_top_targeted.json` is a two-key legacy/neutral
comparison against the pinned audit, run at Inspector commit `4330d1c`.
Both results are detected `GPL-2.0-or-later` with no evaluation error. The
merged audited-reference agreement remains **129/173** with **44** raw
differences: **21** unresolved mains and **23** selected source-backed
expressions or exact texts that disagree with audit labels. The original
LICENSE-3B gate and one-time 202-config collection are unchanged.
