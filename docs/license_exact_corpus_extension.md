# LICENSE-0/1B exact canonical corpus extension

Date: 2026-12-10. Base: accepted `3ac654e`. This bounded extension uses the existing whole-document verifier in `src/license_discovery.py`; it changes only `_TEXT_REFERENCES` and adds official complete text files. `licenseclassifier==2026.10.0` must nominate the one correct ID, then the verifier compares every word and punctuation mark after whitespace-run normalization. The classifier span and score cannot authorize a text. There is no runtime download or general matcher rule.

## Source and byte pins

All new files are unchanged `text/<ID>.txt` from SPDX `license-list-data` v3.27.0, annotated tag `60e0de29cbcf3e83bf9d5e299972a1969516d918`, peeled commit `d46e94e2c78ceede1cfc63cfa0396472d2798d4c`. The commit-pinned `json/licenses.json` SHA-256 is `157789ba91984aecba5c67b84168dbbd41a235b910a7569aa64bf42a88b24290`; its entries confirm each admitted ID is a nondeprecated license. Downloads used `https://raw.githubusercontent.com/spdx/license-list-data/d46e94e2c78ceede1cfc63cfa0396472d2798d4c/text/<ID>.txt`. SHA-256 was checked before writing each file.

| ID and bundled file suffix | SHA-256 |
| --- | --- |
| `ISC` | `f2ec607f67bb0dd3053b49835b02110d5cd0f8eb6da3aac4dc0b142a6b299be9` |
| `Zlib` | `bfb1112d49db5b1daecdfef24bd7e2f3ea0bafb33aa67aa0ab51e2bf8407c03d` |
| `CC0-1.0` | `a2010f343487d3f7618affe54f789f5487602331c0a8d03f49e9a7c547cf0499` |
| `CC-BY-4.0` | `d557539df68e771cc1eedcc91d13f70fca930e508d11eedcafa4b15db49e3744` |
| `CC-BY-SA-4.0` | `cde7883b9050a1104f4ac19a1572aafd6e5d7323b68351aaf51fbf4beba54966` |
| `SHL-0.5` | `e6e27c5b0e01fadc487f39caa237935b7365891bde56b6962188846f1eec6ad2` |
| `CERN-OHL-1.1` | `6d1ef4fa73531fc09cb7e8dbe6d0f11dee648d3d219182f33bfd8eec9dc15f8f` |
| `CERN-OHL-1.2` | `e5d8c837f87ce76c91e5595e71e55e6f25595fb406617563dfe15453ec5e97c3` |
| `CERN-OHL-P-2.0` | `eeecc593866fa1c3b80189c7e3dc0ceb77740557fa92f81771f891cc54c579cb` |
| `CERN-OHL-W-2.0` | `c1432111d0aeefc9d1ced8105d2d4ed07d5dcb1fd43abb5d4616c4f9ef96e08f` |
| `CERN-OHL-S-2.0` | `d6475a84171f0cf7ff52667dea714df268fc65cea42f0bf328b0b70d4cd0ebab` |
| `TAPR-OHL-1.0` | `b388f10f05822629ebd5c9b0779d3043d1a94e7e88ce7bb6b2cf6a098dc012ba` |

Each bundled filename is `spdx-<ID>.txt`. Existing MIT, Apache-2.0, BSD-2-Clause and SHL-0.51 official and reviewed hardware variants retain their prior pins in [the strict verifier checkpoint](license_strict_verifier_checkpoint.md).

## Focused behavior

The new full texts each have exactly one correct raw classifier nomination and resolve through `_document_ids`. Tests cover a substantive grant or duration mutation for each, appended and prepended use restrictions for each, ISC CRLF and whitespace-run variation, ISC owner changes, trimmed Creative Commons tails, and four representative root `discover_licenses` selections. Two concatenated verified texts remain two IDs without an inferred expression. Existing strict negatives and explicit expression semantics remain unchanged. The new official files do not admit arbitrary owner substitutions, Markdown conversion, clause fragments, or notices. The verifier is an exact corpus check, not a general safety proof.

`TAPR-OHL` has no official SPDX v3.27.0 ID or text; the complete text resolves only as `TAPR-OHL-1.0`, and an explicit unversioned declaration remains unresolved. `SHL-2.0` and `SHL-2.1` remain exception-only. Existing explicit `Apache-2.0 WITH` parsing is unchanged. GPL/LGPL `-only` and `-or-later` pairs were excluded: all four official pairs are byte-identical, while raw nominations use deprecated bare IDs for several texts and may return extra spans. An independent probe of all eight commit-pinned official GNU texts confirmed `_document_ids` returns `[]`; the four pair SHA-256 values are `aaf135472f81c5b4a0dca9367e5bb5e9750032b5bebe5442b36e4c0a47430df3`, `fb981668c18a279e285fc4d83fba1e836cc84dd4daa73c9697d3cfd2d8aca6e0`, `5749785c8bdefafcb5d798270ed0a967036fe2ca63dcedade1627565dfef81d2`, and `996af0513df21f7496288951c41428a03c174e9e4a9d63665c57d670f845ccb1`. Text alone cannot establish version semantics.

Focused command: `python -m pytest -q tests/test_license_text_adapter.py tests/test_license_discovery.py tests/test_license_headers.py` (123 passed). Direct static `discover_licenses` checks at the pinned checkout revisions returned Ibex `Apache-2.0` (`19592a1`), VexRiscv `MIT` (`2130484`), CV32E40X `SHL-0.51` (`d952cd6`), NEORV32 `BSD-3-Clause` from the top VHDL header (`3525350`), and Croc `SHL-0.51` (`b301ef4`). The first four previously reported pinned main selections and the Croc direct static selection are unchanged. No affected saved pinned report `main_license` changed, so the 202-row CSV evaluator was not rerun. These are static discovery observations, not simulation or legal conclusions.

Supervisor review also pinned the previously noted final 946-character Creative Commons tail as a fail-closed negative for both CC-BY-4.0 and CC-BY-SA-4.0. `PYTHONDONTWRITEBYTECODE=1 python -m pytest -q tests/test_license_text_adapter.py tests/test_license_discovery.py tests/test_license_headers.py tests/test_license2c_matrix.py` passed 144 tests.

LICENSE-0 and LICENSE-1B remain open for legitimate document variations, GNU expression semantics, the unsupported exact `TAPR-OHL` plan ID, and the broader consumer map. The original LICENSE-2C §7.1 19-row matrix already passed at `f2829a0`; its full gate remains open on LICENSE-1B family and variation coverage. This canonical corpus extension does not close any frozen gate.
