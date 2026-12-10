# LICENSE-3B dominant-class targeted adjudication

Date: 2026-12-10. This is a bounded follow-up to the **single** 202-config
collection pass in `docs/license3b_comparison.md`. The same published flat
config keys, current clean checkout HEADs and independent
`/home/gabcro/Code/Processor_CI/license_audit.csv` evidence paths were used.
No generator, simulator, source mutation, full collection rerun or general
license-text normalization was introduced.

## Reviewed complete-text positives

| Class | Local source and pinned SHA-256 | Review | Outcome |
| --- | --- | --- | --- |
| MIT | RS5 HEAD `b2351f0e8377318f62b6298bfe55740d451cb055`, `LICENSE` SHA-256 `e4db5d1874575db565069a95c861aec4d99ed102ddbe0698f94baf3ade56f88d` | Full standard MIT grant/conditions/disclaimer; compared to SPDX canonical text, only year/owner words differ. The audit identifies this root text and notes Apache-2.0 in selected `rtl/mul.sv`. | The exact full document resolves root `MIT` for RS5, RS5_max and RS5_min; Apache-2.0 remains `other_licenses`. |
| BSD-3-Clause | Aquila HEAD `2e3cdbb2f2e9b794d8eebe3278250f52ecc2acb6`, `LICENSE` SHA-256 `2d5e543815f488189debdb80cd3e042f9f3f51d4dbe55b5a1bb5e12e7a0a29d6` | Full three conditions and disclaimer; compared to SPDX canonical text, only title and owner line differ. The audit identifies this root document. | Exact root document resolves `BSD-3-Clause`; a separately observed Apache-2.0 remains in `other_licenses`. |
| Apache-2.0 | Cores-VeeR-EH1/EH2/EL2 root `LICENSE` is byte-identical across the three clean checkouts, SHA-256 `eb3203ed1cc2086e377b0d6cc7603be45d19739d47101ee2f8813f724be9c353`. The EH1 HEAD is `d04b1c7ae675a63dc4307cacfd10547ec937b928`. | All nine Apache-2.0 operative sections have the same words as SPDX; the local text omits subsection letter markers `(a)`–`(d)` and the nonoperative appendix. The audit cites each root `LICENSE`. The README's contribution-only sentence is not used as main-license evidence. | Each of EH1/EH2/EL2 resolves `Apache-2.0` from the root document. |

`14a0795` adds only these three byte-pinned complete documents to the
existing `_TEXT_REFERENCES` map. It does not wildcard owner lines, remove
clauses or accept classifier scores. Each positive has a substantive
grant/restriction mutation that must remain unresolved through both
`_document_ids` and `discover_licenses`; the focused affected command

```sh
PYTHONDONTWRITEBYTECODE=1 python -m pytest -q -p no:cacheprovider \
  tests/test_license3b_dominant_refs.py tests/test_license_text_adapter.py \
  tests/test_license2c_matrix.py
```

passed **88/88**. The seven affected configurations alone were rerun with
`scripts/compare_license_only.py --keys RS5 RS5_max RS5_min Aquila
Cores-VeeR-EH1 Cores-VeeR-EH2 Cores-VeeR-EL2`; the exact rows and source
pins are in `docs/license3b_dominant_targeted.json` (SHA-256
`12cec15f20fcad5361b8625926296383ce270de41750a13f6e96c3e02a82fa32`).
All seven now agree
with their independently audited main ID. Each reports an incomplete
repository scan, so none asserts exhaustive additional-license coverage.

## README-only CERN-OHL-P-2.0 boundary

Baby-Risco-5 at HEAD `d1528b789bbc314b9b6410f4d142c16c1653387d`
has root `LICENSE` SHA-256
`548ac8343222ee991a06eeabfee0a1010a9bb229343c061819a319f98743090f`.
The installed offline matcher returns **no** raw ID for that document.
Its README (SHA-256
`4666053430ea3a208f0010c96c406236490fb71643fbcd13ad35be2df2705394`)
explicitly says the project uses CERN-OHL-P-2.0, software uses MIT, and
documentation uses CC BY-SA 4.0. Grande-Risco-5 shares the same root
`LICENSE` bytes and has the same role-separated README pattern. The
independent audit cites the root documents for the CERN expected value.
This is plausible processor-specific reference evidence, but a generic
single-expression Markdown link extractor could discard the software and
documentation qualifications. No exact-notice production correction was
made, and the two rows remain unresolved. This is an unsupported legitimate
rendering/scope case, not proof that CERN terms apply to every file.

The EH1 README says only that **contributions** are governed by Apache-2.0;
it does not alone establish the processor's main expression. The reviewed
root document, rather than a broad README sentence rule, supplies the EH1,
EH2 and EL2 results above.

## Current checkpoint

The targeted seven-row correction raises agreement against the 173
previously audited `supported` rows from **45 to 52**; the remaining **121**
differences include 80 raw-expected/unverified complete documents, 26
README-only notices, four no-raw document nominations, five other/ambiguous
raw nominations, four with no applicable processor evidence, one mixed
same-tier ambiguity and one explicit-expression/reference disagreement.
`docs/license3b_dispositions.csv` is the updated row-by-row merged view.
The one-time 202-row raw artifact remains unchanged. LICENSE-3B remains Open
for adjudication; no broad accuracy or legal claim follows from this small
targeted improvement. The nine affected static License modules, including
the pre-existing corpus and both LICENSE-3B regressions, passed **235/235**
after this change, with no skipped cases.

A later grouped review classified nine shared-body GPL-3.0 rows as
`reference_election_unresolved`; see `docs/license3b_comparison.md` for the
current category counts. The 52/173 agreement and 121-difference totals did
not change.
