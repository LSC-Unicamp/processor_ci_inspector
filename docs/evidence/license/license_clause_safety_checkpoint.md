# LICENSE-0/1B complete-clause safety checkpoint

Date: 2026-12-10. Baseline: accepted `baeab65`. Scope: the installed offline
`licenseclassifier==2026.10.0` corpus and the existing expression adapter.
The decision is **no production correction**. LICENSE-0/1B and dependent
LICENSE-2C remain open.

## Reproduced finite cases

The existing `tests/test_license_text_adapter.py` fixture and the three
hardware documents with the SHA-256 pins below were read locally. The
classifier's raw result and `_document_ids` were checked on each case.

| Case | Required result | Current adapter |
| --- | --- | --- |
| MIT, Apache-2.0, BSD-2-Clause fixtures | Respective IDs | Respective IDs |
| VexRiscv `LICENSE`, `230178ba3f6cb6cf94ec301a9208fa6870e62c1ed83f20543f059622c3619760` | MIT | MIT |
| CV32E40X `LICENSE`, `6527a46225891b976fa94f634f6ee0cd22e1c7129d6f11c5c98c997627625fc7` | SHL-0.51 | SHL-0.51 |
| Croc `LICENSE.md`, `b8c7c1f303fd357d83b6572a0b03157e4e4ab20dade3628146baaeffaed7519e` | SHL-0.51 | Unresolved; Markdown heading lies outside span |
| MIT with appended military-use prohibition | Unresolved | Unresolved |
| MIT with prohibition inserted before warranty | Unresolved | Unresolved |
| MIT owner line appended with `; military use is prohibited` | Unresolved | **MIT** |
| MIT with extra `Copyright 2026 Example. No commercial use.` line | Unresolved | **MIT** |
| MIT `without restriction` changed to `subject to no military use` | Unresolved | Unresolved |
| CV32E40X with appended military-use prohibition | Unresolved | Unresolved |
| CV32E40X first `without limitation` changed to `subject to no military use` | Unresolved | Unresolved |

The ordinary MIT owner variation `Copyright (c) 2026 Example contributors`
still resolves to MIT. The two failing owner-line cases are strict known-gap
xfails in the focused test, while that variation and the operative MIT clause
mutation are passing assertions. Existing focused discovery and header tests
exercise explicit `MIT OR Apache-2.0` and `Apache-2.0 WITH SHL-2.1` expression
preservation. The full expression syntax/version/exception criterion is not
proven by this finite matrix.

## Rule decision and boundary

The installed `licenses.json.gz` has 844 recognition entries. MIT,
Apache-2.0, BSD-2-Clause, and SHL-0.51 each use pattern alternatives,
optional text, or wildcard slots. The public classifier returns an ID and a
character span, with no trace of which pattern branches or wildcard words
matched. In both failing MIT cases the added restriction is inside the
reported span. A full-span check or a higher coverage threshold therefore
does not verify complete clauses. Treating all copyright lines as replaceable
would admit the demonstrated restrictions. Treating every owner line as exact
would reject the demonstrated benign variation and many unexamined valid
documents.

The installed `license-expression` index validates declared expressions but
does not provide full license bodies. The classifier patterns are recognition
data rather than an independently verified complete-text reference. The
legitimate-variation boundary for copyright metadata and pattern alternatives
cannot be established from these data. A complete-clause verifier would need
versioned reference bodies and reviewed rules for allowed substitutions,
including hardware texts. No defensible bounded rule was demonstrated, so
`src/license_discovery.py` is unchanged. Croc remains a positive coverage
miss. Neither fuzzy matches nor the new xfails are modified-text-safe proof.

## Verification

```text
python -m pytest -q tests/test_license_text_adapter.py tests/test_license_discovery.py tests/test_license_headers.py
67 passed, 2 xfailed in 0.66s
git diff --check
clean
```

The 202-row CSV evaluator was not rerun because production did not change.
No new mandatory phase or dependency was added.
