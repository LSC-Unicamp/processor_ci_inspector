# LICENSE-3B repeated MIT and SHL documents

Date: 2026-12-10. This is a six-row review following the one-time 202-config
License collection. The independent audit cites each root license file and
has SHA-256 `c502f09cf14834213fdb0f85f8c5fd28dc4d8abcca442f0b8a0b82d63ea096a6`.
The source-identity verifier `8d83db6` confirms those cited bytes match the
evaluated tree. This review does not infer legal status from that audit alone.

| Rows | Complete source document | Full-text review and applicability |
| --- | --- | --- |
| `fedar-e1-rv32i`, `fedar-f1-rv64im` | Root `LICENSE`, 1,067 bytes, SHA-256 `142074874ad9f04dda46ef227d9db1bf3d4ae42703a992629d41ceabc7c93201`; checkout HEADs `dfc88c5d2bdd646ed9c2afcfc948cb6cd7629eb4` and `05c9dad274ac499b86c29b8e519eea5a18d31b71`. | Against pinned SPDX MIT, the sole word-level difference is the filled `2021 Emin Fedar` copyright owner line. Grant, preservation condition and disclaimer are complete. The independent audit cites the root for MIT; both configured rows select MIT after the exact pin. |
| `scarv-cpu`, `vanilla-riscv` | Root `LICENSE.txt`, 1,070 bytes, SHA-256 `c1e4ea74b83e375bfcd12e69b0ec3dcf62fbf959ebb94f47091f1bdced7733d3`; checkout HEADs `123606ff372c39992928222a360aedc06b68b63f` and `22ffff3eed40f169f2918643ce20830f25dd54c7`. | Against pinned SPDX MIT, the sole word-level difference is the filled `2019 Ben Marshall` owner line. Both root main selections resolve to MIT. Scarv has unrecognized dependency documents and `scan_complete=false`; this result does not clear additional-license coverage. |
| `pulpino`, `zero-riscy` | Root `LICENSE`, 10,397 bytes, SHA-256 `b41106a9d0de1cf6ab4ea56bedf677503085c0570248f37fe2cdf657a5e72601`; checkout HEADs `6631c49ba38a9258da44d6b120d902f7b81f9233` and `6f5711fa7020e9306c322afb9acec6c12a68fdf6`. | The complete operative text matches the already pinned CV32E40X SHL-0.51 variant word for word except 17 typographic quotation-mark differences. The independent audit cites this root for SHL-0.51. Both main selections resolve to SHL-0.51. Pulpino's repository scan remains incomplete. |

`21ef92b` adds the three exact complete documents to `_TEXT_REFERENCES`.
`tests/test_license3b_dominant_refs.py` pairs each positive with a substantive
change to its grant terms; both `_document_ids` and
`discover_licenses` must leave the modified document unresolved. The focused
command

```sh
PYTHONDONTWRITEBYTECODE=1 python -m pytest -q -p no:cacheprovider \
  tests/test_license3b_dominant_refs.py tests/test_license_text_adapter.py \
  tests/test_license2c_matrix.py
```

passed **93/93**. Only the six named keys were rerun after the production
commit. Their artifact is `docs/license3b_mit_shl_targeted.json`, SHA-256
`32015bebdb13d630f4897efd6369ff792f0bbcf736ec49a0e06ba048b4d4f034`,
with `inspector_head` `21ef92bd5a338753550d512006fcc241da7e0d13`.
All six main IDs agree with the reviewed audit values. The merged comparison
now has **63/173** supported-reference agreements and **110** differences;
the other evidence tuples and README-only notices were not revisited.
No general owner-line wildcard, score threshold or broad collection rerun was
introduced. LICENSE-3B remains Open.
