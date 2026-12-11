# Ridecore and MRiscv complete mixed-term documents

Date: 2026-12-11. The independent audit labels Ridecore BSD-3-Clause and
MRiscv MIT. Neither label covers the complete applicable document. This
review assigns an exact local text identity to each whole document without
deciding whether its distinct grant blocks form a legal `AND` or `OR` choice.
The selected main fields name the actual text; they are not SPDX standard IDs.

| Job | Source HEAD | Selected document | Why the audit label is insufficient |
| --- | --- | --- | --- |
| Ridecore | `200c6a663e01cb2231004bb2543e7ce8b1c92cca` | Root `LICENSE`, SHA-256 `dc46ff253f0314ab6159675814356a350c6dba4fd96da2793bd0df661e9f4fa3` | The author-based endorsement and disclaimer wording differs from standard BSD-3-Clause; a second Regents grant/disclaimer follows. |
| mriscv | `62c09e4e21058ad5315865df84b57baaabdefb58` | Nearer `mriscvcore/LICENSE`, SHA-256 `2067f0e0da8ff4f124a9b7709587ccadaae5236ffccb2fb099178cd5c9f38a16` | The MIT grant is followed by Regents conditions and disclaimers. The root document is different and cannot replace the nearer component text. |

`e72d51f` requires each exact document, a uniquely resolved configured
processor top and its finite source profile. MRiscv's `IRQ.v` had one Latin-1
byte in a `//` comment; only its pinned whole-file SHA permits comment-byte
masking during top discovery. Both grant blocks have substantive mutation
controls, and peer documents, changed tops/source counts and changed
comment-source bytes fail closed. The relevant focused License and HDL suite
passed **25/25**. `docs/license3b_combined_text_targeted.json` reruns only
the two affected keys at `e72d51f`, with no evaluation errors.

Merged audit-reference agreement remains **129/173**. The **44** raw
differences now comprise **18** unresolved mains and **26** source-backed
selections that disagree with audit labels. This count is not a legal
accuracy metric. No full 202-config collection or simulator was rerun.
