# LICENSE-0/1B/2C bounded full-document verifier checkpoint

Date: 2026-12-10. Base: accepted `bd4a109`. This is one bounded implementation attempt against the fixed reviewed positives and semantic negatives; it does not close the full LICENSE-0, LICENSE-1B, or LICENSE-2C gates in the linked License plan §4.1/§6.

## Rule and corpus

`licenseclassifier==2026.10.0` still nominates IDs, using its installed `licenses.json.gz` (SHA-256 `597fa1c38a63ca68e11b71128d5257ed94cd2a28d433f369bdaab786992b3377`). `license-expression==30.4.4` remains the independent validator for explicit expressions; its SPDX index SHA-256 is `d7594273825a68b2d5676d76d336c560210072f07a77edb193ad608694067596`. Neither a classifier score nor its returned span authorizes a document ID. The adapter now compares the *entire document* against a separately pinned, approved full text for the nominated ID. It normalizes only runs of whitespace, including line endings. Every word and punctuation mark must match. The Croc Markdown form is a complete, explicitly reviewed variant; no general Markdown stripping is performed. A separately pinned benign MIT owner variation is admitted as one whole document; no copyright wildcard or general owner grammar is used. Unknown variants and extra text remain unresolved. Up to two independent, fully verified standard texts may be concatenated; no expression operator is inferred. The explicit SPDX parsing path is unchanged.

The runtime files under `src/license_text_reference/` are repository data. Official SPDX texts were fetched once from `https://raw.githubusercontent.com/spdx/license-list-data/v3.27.0/text/<ID>.txt` during this build. Runtime reads only the bundled files and performs no network operation. The other files are finite reviewed document variants, copied from the existing test fixture or pinned hardware checkout; they are not a general template rule. SHA-256 values pin the exact bytes:

| File | Provenance | SHA-256 |
| --- | --- | --- |
| `spdx-MIT.txt` | SPDX License List 3.27.0 | `b05785f9f18e6716bab63424b11454513b9943a222595b70411009202fc592b5` |
| `spdx-Apache-2.0.txt` | SPDX License List 3.27.0 | `074e6e32c86a4c0ef8b3ed25b721ca23aca83df277cd88106ef7177c354615ff` |
| `spdx-BSD-2-Clause.txt` | SPDX License List 3.27.0 | `f32fb3b417a194167cfad068223fc975ba96c5960513a10f66a3c28720aec1df` |
| `spdx-SHL-0.51.txt` | SPDX License List 3.27.0 | `3a8703a66bc3ac9a0c001549499b2528b01bc0e5a12c6fd968f7551e5b320448` |
| `mit.txt` | Existing MIT fixture; byte identical to VexRiscv `2130484fe93c04edc0f17a4991108fdef9db89b3` `LICENSE` | `230178ba3f6cb6cf94ec301a9208fa6870e62c1ed83f20543f059622c3619760` |
| `mit-benign-owner.txt` | MIT fixture with only `Copyright (c) 2026 Example contributors` substituted | `269cc3d2a9299ca8f8a6e56811679170543ebd6cdcd8226e9fde8e57b308a96c` |
| `apache-2.0.txt` | Existing Apache-2.0 fixture | `6be02a6142e2ffd05c22b3a736367a5269e23623b30ca53ec148820efe764384` |
| `bsd-2-clause.txt` | Existing BSD-2-Clause fixture | `bc358a01db718ebfc94f42c0948cbcb27ab789a1ab247ece713efe498c835043` |
| `shl-0.51-cv32e40x.txt` | CV32E40X `d952cd63bc1b4eb58cd893c28ef8283c781e345e` `LICENSE` | `6527a46225891b976fa94f634f6ee0cd22e1c7129d6f11c5c98c997627625fc7` |
| `shl-0.51-croc.md` | Croc `b301ef4439ab9b55322d2ac31d672fdcc67bc0c6` `LICENSE.md` | `b8c7c1f303fd357d83b6572a0b03157e4e4ab20dade3628146baaeffaed7519e` |

The official SHL text differs from the reviewed hardware copies (including appendix material and Markdown structure), so the hardware documents are separately pinned full-text variants rather than inferred from a broad normalization. The corpus is deliberately finite. Other legitimate license renderings and owner changes may now be unresolved until separately reviewed. This is preferable to promoting unreviewed text to a standard ID; it is a coverage limit, not general modified-text proof.

**Coverage limit:** document text nominated as any ID outside the four listed families is now unresolved even if the prior fuzzy adapter reported that ID. This is a deliberate conservative behavior change, so the full §4.1 standard and hardware-family corpus remains open. Explicit SPDX declarations and source-header expressions are still parsed through their existing path. The vendored reference files preserve upstream bytes, including trailing whitespace in two files; `.gitattributes` treats that directory as external text data for diff whitespace checks.

## Verification and report effect

Command: `python -m pytest -q tests/test_license_text_adapter.py tests/test_license_discovery.py tests/test_license_headers.py` — **72 passed in 0.60 s**. The two previous strict xfails are now passing assertions. The focused cases also cover existing MIT/Apache/BSD fixtures, VexRiscv, CV32E40X, Croc, benign MIT owner and CRLF variation, unknown owner, appended/inserted and operative-clause restrictions, explicit `MIT OR Apache-2.0` and `Apache-2.0 WITH SHL-2.1`, and a modified MIT root document yielding `main_license=None`, `license_status=unrecognized`, no `other_licenses`. `git diff --check` passed.

A read-only static selection check using `discover_licenses` on pinned checkout folders returned Ibex `Apache-2.0` from top SPDX, VexRiscv `MIT` from root `LICENSE`, CV32E40X `SHL-0.51` from root `LICENSE`, NEORV32 `BSD-3-Clause` from top SPDX, and Croc `SHL-0.51` from root `LICENSE.md`. The four previously reported pinned selections did not change; Croc was a positive miss and now resolves in direct static discovery. Croc has a reviewed SHL-0.51 row in the 202-row reference CSV, but no pinned neutral Croc report was generated in this bounded slice; the evaluator was therefore not rerun and no Croc CSV match is claimed. These are static discovery results, not simulation results or a legal determination. The full plan §4.1 corpus (including other license families, versions, and variations) and broad LICENSE-2C classification matrix remain open.
