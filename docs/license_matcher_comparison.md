# LICENSE §4.1 offline matcher safety comparison

Bounded read-only evidence on 2026-12-10, based on accepted `9cb3024` and the
existing `tests/test_license_text_adapter.py` corpus. This is a dependency
comparison, not a production switch, License 1B/2C acceptance, or a claim of
legal equivalence. No package was installed and no network access was used.

## Available candidates and data

| Candidate | Installed data and API | Offline/import cost | Outcome |
| --- | --- | --- | --- |
| `licenseclassifier==2026.10.0` | Public `identify_license(text, coverage_threshold=75.0)` returns SPDX ID and character span. Its installed `licenses.json.gz` contains 844 entries, including MIT, Apache-2.0, BSD-2-Clause, SHL-0.5 and SHL-0.51 patterns; SHL-2.0 and SHL-2.1 text patterns are absent. SHA-256 of the 991,435-byte data file: `597fa1c38a63ca68e11b71128d5257ed94cd2a28d433f369bdaab786992b3377`. The 629,085-byte compiled `scanner.bin.gz` has SHA-256 `0ef9c0cd4b631b59dd2e374b8929a01317cee1f1dc72391bcaef3d3fdc3a08b7`. Installed metadata describes the corpus as converted SPDX patterns tracking a pinned SPDX release, but the source `data/spdx-version.json` is not in this wheel; the exact upstream release cannot be established from installed files. | Pure Python, no declared runtime dependencies; fresh `import licenseclassifier` took 0.06 s and 14,284 KB peak RSS using `/usr/bin/time`. No runtime download. | Broad bounded recognition, **not** complete-clause verification. |
| `license-expression==30.4.4` | Public `get_spdx_licensing().parse(..., validate=True)` parses declared expressions. Its bundled 971,162-byte `data/scancode-licensedb-index.json` has SHA-256 `d7594273825a68b2d5676d76d336c560210072f07a77edb193ad608694067596`. Installed metadata identifies SPDX list 3.26 and ScanCode LicenseDB 32.3.1 (published 2025-01-10). Requires installed `boolean.py==5.0`. | Fresh `import license_expression` took 0.08 s and 27,992 KB peak RSS. Offline. | Suitable for validating an **explicit** expression, not identifying text. |
| `identify`, ScanCode Toolkit, `spdx-tools`, `licensecheck`, `licensee`, `spdx-license-list` | None is installed; `python -m pip cache list` exposed no matching wheel. `identify` was only an illustrative alternative in the plan. | An offline import or corpus comparison could not be run from the available environment. | No evidence to recommend a switch. |

The classifier's installed LRE patterns have wildcard/optional/alternative
constructs: MIT has 3 `__N__` wildcard slots, 15 optional and 21 alternative
constructs; Apache-2.0 has 5/45/25; BSD-2-Clause has 10/31/15; SHL-0.51
has 1/16/0. These counts come from direct inspection of the installed
`licenses.json.gz`, not from an external license corpus. Its public result
does not expose which alternatives or wildcards matched.

## Bounded probes

The temporary script `/tmp/license_matcher_probe_ee5fd686.py` loaded the
existing test constants without changing them, called the library and
`src.license_discovery._document_ids`, and read pinned checkout documents.
Here “false positive” means a deliberately modified negative fixture was
reported as a standard ID; it does not mean a legal determination.

| Text | Raw classifier | Current adapter | Observation |
| --- | --- | --- | --- |
| Canonical MIT, Apache-2.0, BSD-2-Clause fixtures | Correct ID for each | Correct ID for each | 3/3 positive fixtures. |
| Pinned VexRiscv `LICENSE` (1,079 bytes) | MIT | MIT | Selection retained. |
| Pinned CV32E40X `LICENSE` (10,329 bytes) | SHL-0.51, span `0:10300` | SHL-0.51 | Selection retained; trailing `END OF TERMS AND CONDITIONS` is allowed by adapter. |
| Croc `LICENSE.md` (10,243 bytes), another SHL-0.51 sample | SHL-0.51, span `36:10212` | unresolved | Adapter rejects Markdown heading outside span; a bounded positive coverage miss. |
| `airisc_core_complex/LICENSE` (4,652 bytes), SHL-2.1 notice | no ID | unresolved | Contains an explicit `Apache-2.0 WITH SHL-2.1` declaration; there is no SHL-2.1 text pattern. The declaration is separately parseable, but this short notice is not a complete SHL-2.1 license text. |
| MIT plus appended military-use prohibition | MIT | unresolved | Raw false positive, adapter catches trailing text. |
| MIT with inserted military-use prohibition before warranty | no ID | unresolved | Both reject this particular insertion. |
| MIT with `Copyright (c) 2016 Spinal HDL contributors; military use is prohibited` replacing the notice | MIT | MIT | **False positive in both**, inside matched span. |
| MIT with an added `Copyright 2026 Example. No commercial use.` line | MIT | MIT | **False positive in both**, inside matched span. |
| MIT clause `without restriction` replaced by `subject to no military use` | no ID | unresolved | Both reject this particular clause change. |
| SHL-0.51 plus appended military-use prohibition | SHL-0.51 | unresolved | Raw false positive, adapter catches trailing text. |
| SHL-0.51 first `without limitation` changed to `subject to no military use` | no ID | unresolved | Both reject this particular clause change. |
| Unrelated prose | no ID | unresolved | Negative control. |

The original corpus plus two pinned selections are 5 clean positive documents,
7 modified negative documents, and one unrelated negative control; the two
additional hardware samples are reported separately. The raw classifier
identified 4 of the 7 modified
documents as standard IDs; the current adapter identified 2 of the 7. The
matrix is too small to estimate general error rates. No positive false
negative occurred in those five texts; the Croc Markdown document is an
additional adapter coverage miss. The test fixture's MIT text is
whitespace-normalized identical to pinned VexRiscv. A simple full-text
whitespace comparison against that fixture rejects the added copyright line
and keeps VexRiscv, but it provides no independent SHL reference and would
reject legitimate variants absent from its reference set.

`license-expression` validated `MIT OR Apache-2.0`, `MIT AND Apache-2.0`,
`Apache-2.0 WITH SHL-2.1`, and `SHL-0.51` verbatim; it rejected
`Apache-2.0 WITH MadeUp` and incomplete `MIT OR` with `ExpressionError`.
Those tests establish syntax/identifier validation only. A standalone
exception text cannot establish its base license, and separate matched texts
cannot establish `OR` or `AND`.

## Strict verification feasibility and recommendation

The current adapter checks text **outside** returned spans. The two copyright
mutations show why checking span boundaries cannot verify all clauses. The
matcher may back-fill a preceding copyright region, and its pattern language
has wildcard slots that can consume arbitrary words. Raising the coverage
threshold or requiring a full-span match would still allow edits inside those
slots. Treating every `Copyright ...` line as interchangeable would likewise
allow a substantive restriction in what appears to be an owner line.

Strict complete-clause verification would need an independent, versioned
reference for each supported license and a normalization policy that compares
every operative clause, with only narrowly specified metadata substitutions.
The installed `license-expression` index has identifiers, not canonical
license bodies. The classifier's installed LRE data is recognition-oriented,
includes wildcards/optional clauses, and lacks a public match trace; converting
it into a strict verifier or curating full texts would require a separately
reviewed template corpus or a new matching implementation. No such safe,
lightweight library-backed verifier was demonstrated offline in this task.
Exact comparison to the three existing fixtures is viable only as a bounded
guard; making it the sole matcher would lose SHL-0.51 from the pinned
CV32E40X selection and would narrow support for valid variants. Pinned
VexRiscv MIT survives that particular exact MIT comparison.

**Recommendation:** retain the present pinned dependencies and bounded
recognition behavior as evidence, but keep full License 1B/2C open. Do not
promote fuzzy or span-complete results to a general modified-text-safe
classification. Require an independently sourced, pinned full-text/variation
corpus and negative cases covering copyright additions and in-clause changes
before considering a strict verifier or another production matcher.

## Reproduction and limits

Executed in the repository without writes to production files:

```text
python -m pip cache list | rg -i 'license|spdx|scan|reuse|classif'   # no matches
PYTHONPATH=. python /tmp/license_matcher_probe_ee5fd686.py           # 13 case rows; expression/data output above
/usr/bin/time -f '...%e...%M' python -c 'import licenseclassifier'     # 0.06 s; 14284 KB
/usr/bin/time -f '...%e...%M' python -c 'import license_expression'     # 0.08 s; 27992 KB
```

The temporary script was outside the repository and is not a pinned test
artifact. Measurements are single-run local process observations, not a
performance benchmark. Pinned documents were read at CV32E40X
`d952cd63bc1b4eb58cd893c28ef8283c781e345e` (file SHA-256
`6527a46225891b976fa94f634f6ee0cd22e1c7129d6f11c5c98c997627625fc7`)
and VexRiscv `2130484fe93c04edc0f17a4991108fdef9db89b3` (file SHA-256
`230178ba3f6cb6cf94ec301a9208fa6870e62c1ed83f20543f059622c3619760`).
Additional read-only hardware samples came from Croc `b301ef4439ab9b55322d2ac31d672fdcc67bc0c6`
(`LICENSE.md` SHA-256 `b8c7c1f303fd357d83b6572a0b03157e4e4ab20dade3628146baaeffaed7519e`)
and `airisc_core_complex` `af8bc31ba947875f709bd7cfe97b5ae0e68b87fc`
(`LICENSE` SHA-256 `408717f928b9f9024ef7154b057ff9907d5343a15bd1432659974fa67f7dcc95`).
They broaden hardware coverage but do not supply independent canonical
full-text references or prove broad valid-variation coverage.
