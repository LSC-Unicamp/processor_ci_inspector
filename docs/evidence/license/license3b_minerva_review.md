# Minerva project text review

Date: 2026-12-11. The independent survey labels Minerva BSD-2-Clause, and the
README uses that name, but the complete root `LICENSE.txt` contains an
additional contribution and “otherwise noted” paragraph. The detector now
uses `LicenseRef-Minerva-Project-Text` only for that exact 1,694-byte document,
the exact applicability README, and the pinned generated Amaranth source
profile. The reference names the actual text, not standard BSD equivalence.

The source HEAD is `6109879ea78c7f026ef42dc8ad7ae7780ab95ca1` and
the config SHA-256 is `dab97c9af2653ab59131a93f148a0220178e3311dfae9229ed01bf235769259f`.
The document and README SHA-256 values and bundled definitions are recorded
in `docs/license_local_reference_contract.md`. Focused controls reject a
changed term, changed README, changed generated top and competing root terms.
`docs/license3b_minerva_targeted.json` is the one-key legacy/neutral rerun
on commit `1ed49cc`; it reports the local text main and no evaluation error.

The merged audited-reference agreement remains **129/173**. There are **44**
raw differences: **23** unresolved mains and **21** source-backed selected
mains that disagree with the audit label. The accepted LICENSE-3B comparison
gate and its one-time 202-config collection are unchanged.
