# Pinned GNU election recheck for 11 unresolved mains

Date: 2026-12-11. `scripts/audit_gnu_election.py` scans the union of each
published config's selected original/simulation paths and root `README*`
files, recording config SHA, checkout HEAD, root license digest, readable
notice hits and missing selected paths in
`docs/license3b_gnu_election_recheck.json`. It does not inspect the generic
GPL/LGPL body as a project election or execute generators.

Eight rows share the same 35,149-byte GPLv3 body SHA-256 beginning
`3972dc97`; Fuxi and Stardusten have distinct GPLv3 body renderings, and
simple_riscv_cpu has an LGPLv3 body. Nine rows have no selected-source or
README license mention; the two project README mentions found are:

| Project | Exact selected-scope hit | Limit |
| --- | --- | --- |
| phoeniX | `README.md:21` says “GNU V3.0 license” | No only/or-later election. |
| Fuxi | `README.md:102` says “License GPLv3” | No only/or-later election; generated `Fuxi.v` is absent. |

The other absent selected paths are `nucleusrv/generated/Core.v` and
`ritter-soc/project/al_ip/gowin_cells_behav.v`; the report does not claim
those unprepared files were inspected. All existing readable selected paths
were scanned. The GPL body appendix's “or any later version” instructions
are general template wording, not a statement that a particular project
chose that option. The LGPL body has the same applicability limit.

The pinned nucleusrv configuration also selects
`src/main/scala/components/AluControl.scala` (SHA-256
`d368719a7831e5a56d5287b9a625256eb0652bd1de3191317915d2c9daf83ff0`)
at source HEAD `ab5fa804685db76f20a565d15b6974e507060622`. Its header
explicitly says Apache-2.0; the root `LICENSE` is the GPLv3 body (SHA-256
`3972dc9744f6499f0f9b2dbf76696f2ae7ad8af9b23dde66d6af86c9dfb36986`).
The selected top source `Core.scala` has no license declaration in its header.
This is component-scope evidence, not an election for the processor as a
whole. Resolving the GPL only/or-later choice alone would not establish one
license for all selected nucleusrv sources; `generated/Core.v` is still
unavailable for inspection.

This recheck supplies no safe new main expression. The fixed 17 unresolved
mains, 130/173 raw audit agreements and 26 selected source-backed audit
disagreements remain unchanged. A specific project election or prepared
generated-file notice would be new evidence; substituting deprecated bare
`GPL-3.0`/`LGPL-3.0` survey labels would conceal the election question.
