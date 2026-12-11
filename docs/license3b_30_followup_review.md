# Six Risco hardware, software and documentation roles

Date: 2026-12-11. This follows `docs/license3b_32_followup_review.md`.
The six Baby/Risco/Grande configurations all had an unresolved main because
three root documents shared one scope. Their pinned READMEs explicitly assign
the processor project to `LICENSE`, software to `LICENSE-MIT`, and
documentation to `LICENSE-CC`. A single `AND` expression or a vote among the
three files would misstate those roles.

`6b76777` supports only those six exact profile combinations. It verifies the
unique configured processor top, source directory/count, complete root CERN
text (SHA-256 `548ac8343222ee991a06eeabfee0a1010a9bb229343c061819a319f98743090f`),
the MIT and CC document hashes, exact English README and any required
Portuguese README before selecting
`LicenseRef-Risco-Project-CERN-Text`. The bundled CERN body differs from the
published standard text, so the local reference preserves its actual bytes
without calling it `CERN-OHL-P-2.0`. The other fields carry the README's MIT
software and CC BY-SA 4.0 documentation **declarations**; their pinned
document bytes are not asserted to equal the published standard texts.
`license_evidence.role_assignments` retains all three paths, stated roles and
hashes. A changed grant, role document, README, source scope, invalid top
declaration or second top fails closed in focused fixtures.

`docs/license3b_30_followup_targeted.json` pins the six source/config tuples,
Inspector commit `6b76777`, main/other selections, evidence paths, statuses
and zero evaluation errors. The combined static License and HDL-discovery
suite passed **391/391**. No simulator or 202-config collection was rerun.

The audit labels the project `CERN-OHL-P-2.0`, while the selected exact local
text differs. Raw reference agreement therefore stays **129/173**, with
**44** differences: 24 unresolved mains and 20 source-backed selections
disagreeing with audit labels. The 24 unresolved mains comprise nine GNU
elections, six unverified/altered documents, three remaining README/scope
cases, three ambiguous nominations, and one each of mixed same-tier terms,
incomplete project notice and absent defined processor terms.
