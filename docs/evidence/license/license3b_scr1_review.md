# SCR1 project Solderpad exception attribution

Date: 2026-12-11. The source checkout at HEAD
`ebb5e3551a9d93c0ee95f0b767dd878b8927e702` contains a root
`LICENSE` with SHA-256
`6823a19d8397f32c94d1197c0b1e917d93d5f2efdfcb10ef0deb6afd9bc15da7`.
After a UTF-8 BOM and one blank line are normalized, its complete operative
words match the independently pinned official SPDX v3.27.0 SHL-2.0
**exception** text (SHA-256
`0d4bb5faca4b9bb1b22a56369bc7f3380a8ee5a2d228f0ebcd2fe95d8b10a62f`).
The [SPDX SHL-2.0 entry](https://spdx.org/licenses/SHL-2.0.html) says it is
used with Apache-2.0, and the [SPDX exception index](https://spdx.org/licenses/exceptions-index.html)
lists it as an exception. The exception itself incorporates Apache-2.0 by
reference. Bare `SHL-2.0` is not a standalone SPDX license ID.

Exception text alone still does not elect a processor license. The exact
README (SHA-256
`18eeb2fa460c0e6d4aea6c4015d51c62e315a9a87d1738f0b6c5a281c5259596`)
explicitly says SCR1 is open sourced under the SHL license and points to
`LICENSE`. The uniquely resolved configured `scr1_core_top.sv` points to
that file; its full SHA-256 is
`27f06641ee2a04fdbc38ad93ba0e19f2153398c8ec00101b5500bfcd368a11a4`.
All 21 selected SystemVerilog source path names/order are pinned. Two
dependencies had Latin-1 copyright signs in leading comments; only their
exact file hashes permit comment-byte masking during top discovery. A changed
term, README, top, source path profile or decoder file fails closed.

On that combined evidence, `3aaada0` selects
`Apache-2.0 WITH SHL-2.0`. The audit's bare `SHL-2.0` omitted the base
license and is not copied. The related focused License, HDL and hardware-ID
suite passed **55/55**. `docs/license3b_scr1_targeted.json` is the one-key
legacy/neutral rerun at commit `f2ab4ed` with zero evaluation errors and
all three evidence paths retained.

Merged audit-reference agreement remains **129/173**. The **44** raw
differences now comprise **20** unresolved mains and **24** source-backed
selected expressions or exact texts that disagree with audit labels. The
original one-time 202-config LICENSE-3B gate remains accepted and was not
repeated.
