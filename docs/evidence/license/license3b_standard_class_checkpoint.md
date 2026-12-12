# LICENSE-3B BSD and Apache complete-text class correction

Date: 2026-12-10. This follows the pinned 52-row read-only complete-text
class review at `50ae20a`. Of its 21 non-MIT benign candidates, 16 were
selected for a bounded exact-reference correction: ten BSD-3-Clause
(`Minimax`, `NF5`, `RISCuinho`, `ataradov_riscv`, `homemade-riscv`, `potato`,
`riscado-v`, `riscv-self`, `riscv-simple`, `saturn`), four BSD-2-Clause
(`f32c`, `kleine-riscv`, `mmRISC-1`, `riscv-invicta`) and two Apache-2.0
(`SiFive_Freedom_E310`, `tinyriscv`). The independent audit cited a complete
root document for each; source HEADs and cited-file SHA-256 values are
listed in `docs/license3b_text_class_review.md` and were checked again
before copying. `tests/test_license3b_standard_class_batch.py` pins the
SHA-256 of every copied byte sequence.

Word-level comparison with the pinned SPDX family text found the same
operative grant, redistribution conditions and disclaimer in these 16.
Differences are filled owner/year lines, nonoperative headings, numbering
markers, or filled Apache appendix copyright notices. The exact complete
source documents were added as references in `d5b0e40`; no owner wildcard,
clause deletion or fuzzy threshold was introduced. Each positive has a
substantive grant/redistribution mutation that must remain unresolved via
both `_document_ids` and `discover_licenses`. The directly affected command

```sh
PYTHONDONTWRITEBYTECODE=1 python -m pytest -q -p no:cacheprovider \
  tests/test_license3b_standard_class_batch.py \
  tests/test_license3b_mit_class_batch.py \
  tests/test_license3b_dominant_refs.py \
  tests/test_license_text_adapter.py tests/test_license2c_matrix.py
```

passed **130/130**. Only these 16 keys were rerun with
`scripts/compare_license_only.py --keys` after the production commit. The
artifact `docs/license3b_standard_class_targeted.json` has SHA-256
`81b786aa572056bcf037d9a71dfa483d7ec9b38237e328caa834583eb91748d2`
and `inspector_head` `d5b0e40173324b879aeb11dae07df43eb35016e1`.
All 16 now select the independently audited main ID; eight have
`scan_complete=true` and eight have incomplete repository scans. This
establishes their main selection, not exhaustive additional-license coverage.

Five other non-MIT candidates were withheld. `black-parrot` and
`riscv-mini` replace holder/contributor warranty or liability subjects in
their BSD-3-Clause disclaimers; `KianV`, `nerv` and `yarvi` replace named
warranty/liability subjects in ISC text. These are not mere owner-line,
heading or marker differences. They remain unresolved pending a separate
authoritative variation or reference review; no standard-ID main was
promoted from them.

The merged comparison advances from **84/173** to **100/173**
supported-reference main agreements. **73** differences remain, including
15 raw-expected strict-text misses, 26 README-only notices, nine GPL
reference-election ambiguities and other scoped/reference conflicts.
The one-time 202-config collection artifact was not repeated and LICENSE-3B
remains Open.
