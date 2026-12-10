# LICENSE-3B repeated document groups

Date: 2026-12-10. This reviews three repeated tuples in the saved one-time
202-config License collection. The audit CSV SHA-256 is
`c502f09cf14834213fdb0f85f8c5fd28dc4d8abcca442f0b8a0b82d63ea096a6`.
The independent source-identity verifier at `8d83db6` proves the cited survey
files are byte-identical to the current checkouts. It does not prove the
audit's expression interpretation. No full collection rerun was made.

| Group | Cited complete document and applicability | Review and result |
| --- | --- | --- |
| Flute (3), Piccolo (2) | Both root `LICENSE` files have SHA-256 `08333bdb2c9829f46fca3d4cd63fd3fcfcf5d48abab7869590fb65acf6e9e7cc` (11,344 bytes). Flute HEAD `9b2b056527429e509c719c417a588b3ea594949b`; Piccolo HEAD `8a80b63af7e0036833836c91fc95f18f74c5fafa`. The independent audit cites each root document for Apache-2.0. | Word-by-word against the pinned SPDX Apache-2.0 body, the only difference is the filled `2018 Bluespec, Inc.` copyright placeholder. The full text includes all operative sections and the appendix. Exact full-document reference `flute-apache-2.0.txt` now resolves all five root selections as Apache-2.0. Other unrecognized dependency documents still make repository scan coverage incomplete. |
| FemtoRV (4) | Root `LICENSE` SHA-256 `dae852f7354066fe13901a60a49ac4f7e45b9ae16fec901e12e24218da0ea999` (1,518 bytes), HEAD `5c08c870315c09ccd9ec64ccde20ab3375b3f273`. The independent audit cites this root file for BSD-3-Clause. The selected RTL is under `FemtoRV/`, whose nearer `FemtoRV/LICENSE.md` has SHA-256 `4caeba424dffe90d86ffa92e9c232a82143181f304f2b48281ea2ff544fea9f7`. | The root has the standard three BSD conditions and disclaimer; its complete text differs from the pinned SPDX body only by title and owner-line words, so `femtorv-bsd-3-clause.txt` is an exact reference. The nearer component document has different formatting, a `<copyright holder>` placeholder and a changed liability subject (`<COPYRIGHT HOLDER>` instead of the standard holder-or-contributors language). It remains unresolved and prevents promotion of root BSD to the configured component's main license; root BSD appears only in `other_licenses`. The four audited main IDs remain unproven. |
| Sodor (4) | Root `LICENSE` SHA-256 `60d5d1530a4b0336dd5e968ce06a84b587e3d0b99789892c1f13ab68485acd5f` (1,476 bytes), HEAD `e5638c39e5750ea98527547fbc3f9d269c451f3a`. The independent audit cites it for BSD-3-Clause. | It has three redistribution conditions, but refers to two disclaimer paragraphs with different Regents warranty/liability language. It is not the pinned SPDX BSD-3-Clause full text. The installed fuzzy matcher nominates BSD-3-Clause, while strict whole-document verification rejects it. No standard-ID reference was added; the four rows remain `reference_modified_terms_unresolved`. |

The two new positive full texts are checked by
`tests/test_license3b_dominant_refs.py`. Each is paired with a change to an
operative grant/redistribution clause that must remain unresolved through
both `_document_ids` and `discover_licenses`. The directly affected command

```sh
PYTHONDONTWRITEBYTECODE=1 python -m pytest -q -p no:cacheprovider \
  tests/test_license3b_dominant_refs.py tests/test_license_text_adapter.py \
  tests/test_license2c_matrix.py
```

passed **90/90**. Production reference and test commit: `aebe094`.

Only these 13 keys were rerun with `scripts/compare_license_only.py --keys`
after that commit. Their exact rows are in `docs/license3b_repeated_targeted.json`
(SHA-256 `13f2353a3183128a70f0dc8d06e30fbbec6a5859e0cf4e61e26c7eaba888f6e8`,
`inspector_head` `aebe0949575cb07d411030d7c6d3d7f65c94761b`). Five Apache rows
now agree with the independent audit. The four FemtoRV and four Sodor rows
remain unresolved for the reasons above. The merged disposition CSV now has
**57/173** supported-reference main agreements and **116** differences. This
does not establish broad accuracy or legal status, and LICENSE-3B remains Open.
