# LICENSE-0/1B finite document variation checkpoint

Date: 2026-12-10. Base: accepted `183c515`. This audit adds only `tests/test_license_variation_corpus.py`; production matching and reference data are unchanged. It applies the fixed License plan §4.1 and §LICENSE-1B criteria to seven complete-text families plus one BSD-3-Clause canonical gap control. Classification here is technical fixture evidence, not a legal conclusion.

## Independent sources and byte pins

The canonical inputs are the existing `src/license_text_reference/spdx-<ID>.txt` files from SPDX `license-list-data` v3.27.0, peeled commit `d46e94e2c78ceede1cfc63cfa0396472d2798d4c`, URL pattern `https://raw.githubusercontent.com/spdx/license-list-data/<commit>/text/<ID>.txt`. The test checks their exact SHA-256 bytes before classification. The source alternatives are independently pinned complete documents, not invented owner edits. The test checks each **whitespace-normalized complete word stream** against a pinned SHA-256; for the Apache presentation case it also feeds the exact independently sourced v3.0 bytes. Its reconstruction recipes are limited to the documented source differences. SHA-256 below is lowercase hex.

| ID | canonical SHA-256 | alternative source and exact source SHA-256 | test word-stream SHA-256 |
| --- | --- | --- | --- |
| MIT | `b05785f9f18e6716bab63424b11454513b9943a222595b70411009202fc592b5` | VexRiscv `2130484fe93c04edc0f17a4991108fdef9db89b3` `LICENSE`, bundled as `mit.txt`, `230178ba3f6cb6cf94ec301a9208fa6870e62c1ed83f20543f059622c3619760` | `48fa0b1833a4b4a40b22d19d01676402d38298f97f2d43d088b2d98b06d9ae8d` |
| Apache-2.0 | `074e6e32c86a4c0ef8b3ed25b721ca23aca83df277cd88106ef7177c354615ff` | SPDX v3.0 peeled commit `01f0411ded9adc3f44c922ca6c0859b61d5bdd88`, `text/Apache-2.0.txt`, `d6cddc6b22174866da614a003e4132d1cfbb6d569cef79b19d3f8ef60c49808b` | `0ffddef9e48f8a09aed5caf2d44f7ba1c1be2d9b8e0a6f693b1635b2d5566645` |
| BSD-2-Clause | `f32fb3b417a194167cfad068223fc975ba96c5960513a10f66a3c28720aec1df` | SPDX v3.0 `text/BSD-2-Clause.txt`, `588761de43f6892adda69b67ab5854625434e03dfe8548c37c4104bdea4ef9a9` | `9aa791f39a07483442963937bbaba366ed62d024289aacabbcab7675ace882e1` |
| ISC | `f2ec607f67bb0dd3053b49835b02110d5cd0f8eb6da3aac4dc0b142a6b299be9` | SPDX v3.0 `text/ISC.txt`, `2b2739572b6ac4820d1895705f4228c2884fcc099ecbace557f2905d3c7c405f` | `1904ad21c37f087eee7780cf8ae387d0cf4692940d4190c36d3bb83d88791d7a` |
| Zlib | `bfb1112d49db5b1daecdfef24bd7e2f3ea0bafb33aa67aa0ab51e2bf8407c03d` | SPDX v3.0 `text/Zlib.txt`, `82403618494f4e6157fabc788c6d85927de78ce0be9999e8c97edc3103f9d464` | `d5e87210968d5ac00d80f31b3f9ad4aa19cd88c8a5bb9158c63430abd20a2069` |
| SHL-0.51 | `3a8703a66bc3ac9a0c001549499b2528b01bc0e5a12c6fd968f7551e5b320448` | Croc `b301ef4439ab9b55322d2ac31d672fdcc67bc0c6` `LICENSE.md`, bundled as `shl-0.51-croc.md`, `b8c7c1f303fd357d83b6572a0b03157e4e4ab20dade3628146baaeffaed7519e` | `96eb1817f682ffe2088bacbb631f819c2f4d350a532fd2364f3e0bfb0ab1c3f7` |
| CERN-OHL-W-2.0 | `c1432111d0aeefc9d1ced8105d2d4ed07d5dcb1fd43abb5d4616c4f9ef96e08f` | GitHub Choose a License `github/choosealicense.com` commit `123b52f40b410e9b0f9b15763373ef263a9c7284`, `_licenses/cern-ohl-w-2.0.txt` full file `89d0aa51667f57200ea59d7dea37d4604b44e166c7885099bcac29e23d8f25ce`, extracted body after second `---\n` `e258a9c6833bfd17fb90252df8c33e29d13fabc2768508248927824c17878db7` | `e6340e1037320cbdc4110b54a9672f83fae8e5890f6207f742ce888bc02d5ead` |

Pinned URLs for the two new source sets: `https://raw.githubusercontent.com/spdx/license-list-data/01f0411ded9adc3f44c922ca6c0859b61d5bdd88/text/<ID>.txt`; `https://raw.githubusercontent.com/github/choosealicense.com/123b52f40b410e9b0f9b15763373ef263a9c7284/_licenses/cern-ohl-w-2.0.txt`. SPDX v3.0 tag object is `ca5f3e3879cf0ba35daf378f57822f0a93d1f72d`. Independent source checks compared the **entire normalized word stream** against the test recipes, not just a sampled excerpt.

Apache v3.0 has only whitespace/layout differences from v3.27.0; its exact 10,409 source bytes are embedded and passed to `_document_ids`. BSD v3.0 has ` . All rights reserved.` after the owner placeholder. ISC v3.0 omits the title colon and prints `and /or`. Zlib v3.0 adds a copyright placeholder in the title line. The Choose a License CERN body closes a split `CERN- OHL-W` name, capitalizes the section heading `Modifying`, and uses `licence` in one patent phrase. These are the only non-whitespace changes reconstructed. MIT and Croc alternatives are read directly from bundled complete project documents. This finite evidence supports those specific word streams; it does not establish a general variable-field rule.

## Observations

`PYTHONDONTWRITEBYTECODE=1 python -m pytest -q tests/test_license_variation_corpus.py` produced **33 passed, 5 expected failures**. All seven canonical and all seven CRLF/whitespace-run positives passed. MIT, Apache-2.0, and SHL-0.51 alternative positives passed. BSD-2-Clause, ISC, Zlib, and CERN-OHL-W-2.0 alternative positives returned `[]` through real `_document_ids` and are pinned expected failures. Both matched negative classes passed for all seven canonicals and alternatives: a prepended copyright notice with `No commercial use` and an operative-clause restriction. These are finite syntactic safety cases only. The test also verified explicit `Apache-2.0 WITH SHL-2.0/2.1` declarations separately and rejected standalone complete SPDX v3.27.0 `SHL-2.0` exception text (2,750 bytes, SHA-256 `0d4bb5faca4b9bb1b22a56369bc7f3380a8ee5a2d228f0ebcd2fe95d8b10a62f`); its compressed bytes are embedded to keep the test offline.

## Additional BSD-3-Clause canonical gap

The coordinator requested this eighth control after the initial seven-family matrix. SPDX v3.27.0 peeled commit `d46e94e2c78ceede1cfc63cfa0396472d2798d4c` `text/BSD-3-Clause.txt` is a complete 1,460-byte document with SHA-256 `5a93d5831e1297ab10fe643e1a631e83be392896da14ee2951285a79012df69d`. Its exact bytes are compressed in the test and checked after decompression. The canonical `_document_ids` result is `[]`, recorded as the fifth expected failure because `_TEXT_REFERENCES` has no BSD-3-Clause full-document entry. A matched operative-grant mutation replacing `with or without modification, are permitted` with `only for noncommercial use, are permitted` also returns `[]` and passes. `_readme_expression("BSD-3-Clause")` separately validates the explicit SPDX identifier; that does not identify the full text. No owner variant or formatting claim is made for this added gap control.

A narrow future correction can add the exact four pinned variant word streams and the BSD-3-Clause canonical full text as references, after reviewing classifier nominations and the complete source differences. The evidence does not justify owner/year wildcards, clause tolerance, Markdown stripping, or a matcher switch. The original LICENSE-0/1B gates **remain open**: four verified complete variants and the BSD-3-Clause canonical document fail here, and the plan's other hardware, GNU version-election, Creative Commons and broader real-document variation coverage is outside this finite slice. No broad CSV, report comparison, simulation, or production change was made.

## Supervisor production correction

After accepting the audit as `5114699`, the supervisor independently fetched
the four commit-pinned complete source files named above and the official
SPDX v3.27.0 BSD-3-Clause text. SHA-256 and the complete normalized word
streams matched the pinned audit values. Their exact bytes are now bundled
under `src/license_text_reference/` and selected only by the existing strict
whole-document verifier: SPDX v3.0 BSD-2-Clause, ISC and Zlib; Choose a
License CERN-OHL-W-2.0 body; and SPDX v3.27.0 BSD-3-Clause. The installed
classifier nominated the correct single ID for all five before the reference
addition. The five former expected failures are now ordinary positive
assertions, and a root BSD-3-Clause document selects that ID as an inferred
main license through `discover_licenses`.

The added references are exact, independently pinned complete texts. No
owner wildcard, fuzzy score, clause substitution, or generic normalization
was added. The operative-clause and copyright-line restriction negatives
remain unresolved. The focused variation, text-adapter, discovery, header
and LICENSE-2C matrix suite passed 182 tests after the correction. This
addresses the five demonstrated corpus misses only; GNU declaration and
hardware-ID evidence are reviewed separately before LICENSE-0 status is
decided. No simulator or broad CSV evaluation was run for this static
fixture correction.
