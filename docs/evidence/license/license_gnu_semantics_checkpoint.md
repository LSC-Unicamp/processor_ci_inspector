# Bounded GNU declaration semantics checkpoint

Date: 2026-12-10. Base: accepted `f5b65fc38e63331b92dd6ab094b6acde94169638`.
This finite LICENSE-0/1B check follows the fixed License plan §4.1 and §4.4:
an official GPL/LGPL body does not state the project's `-only` versus
`-or-later` election. It adds a real static-discovery test, with no production
rule or source change. It does not close LICENSE-0, LICENSE-1B, or LICENSE-2C.

## Pinned inputs

Official texts come from SPDX `license-list-data` tag `v3.27.0`, annotated tag
`60e0de29cbcf3e83bf9d5e299972a1969516d918`, peeled commit
`d46e94e2c78ceede1cfc63cfa0396472d2798d4c`, path `text/<ID>.txt`.
The audit at [standard corpus](license_standard_corpus_audit.md) records the
source and independent download verification. Both `-only` and `-or-later`
files for each family were checked against the pinned SHA-256 and found
byte-identical at this commit. The test bundles deterministic gzip copies
under `tests/fixtures/license_gnu/`, decompresses both members, checks pair
equality and the pinned original-text SHA-256 before discovery. No external
cache or network is needed, and the four body rows cannot silently skip on a
clean checkout.

| Official pair | SHA-256 of either body |
| --- | --- |
| GPL-2.0-only / GPL-2.0-or-later | `aaf135472f81c5b4a0dca9367e5bb5e9750032b5bebe5442b36e4c0a47430df3` |
| GPL-3.0-only / GPL-3.0-or-later | `fb981668c18a279e285fc4d83fba1e836cc84dd4daa73c9697d3cfd2d8aca6e0` |
| LGPL-2.1-only / LGPL-2.1-or-later | `5749785c8bdefafcb5d798270ed0a967036fe2ca63dcedade1627565dfef81d2` |
| LGPL-3.0-only / LGPL-3.0-or-later | `996af0513df21f7496288951c41428a03c174e9e4a9d63665c57d670f845ccb1` |

Installed adapters: `licenseclassifier==2026.10.0`, engine
`licenses.json.gz` SHA-256
`597fa1c38a63ca68e11b71128d5257ed94cd2a28d433f369bdaab786992b3377`
and `scanner.bin.gz` SHA-256
`0ef9c0cd4b631b59dd2e374b8929a01317cee1f1dc72391bcaef3d3fdc3a08b7`;
`license-expression==30.4.4`, SPDX index SHA-256
`d7594273825a68b2d5676d76d336c560210072f07a77edb193ad608694067596`.
These installed-data pins are from [the strict verifier checkpoint](license_strict_verifier_checkpoint.md)
and [standard corpus audit](license_standard_corpus_audit.md).

## Focused observations

`tests/test_license_gnu_semantics.py` uses `discover_licenses` with authentic
neutral core-config inputs and direct HDL discovery. Four official body-only
root `LICENSE` cases return no main ID, no other ID, and `unrecognized` with
the document path retained. Eight top-source SPDX declarations preserve the
exact GPL-2.0/3.0 and LGPL-2.1/3.0 `-only` or `-or-later` expression. Separate
`OR` and `AND` declarations retain their operators. Invalid declarations and
conflicting elections yield `ambiguous`, without electing a main expression;
independently valid candidates remain in `other_licenses`. An applicable root
README `GPL-3.0-or-later` notice is selected as `inferred`. A configured
`GPL-3.0-or-later` top source and separate unconfigured vendor
`GPL-2.0-only` source produce main and other expressions respectively.

Command: `PYTHONDONTWRITEBYTECODE=1 python -m pytest -q -p no:cacheprovider tests/test_license_gnu_semantics.py`
— **19 passed in 0.23 s**. This is static discovery only; no HDL simulation,
repository collection, or 202-row CSV comparison was run. No genuine
production bug was demonstrated by this finite set, so no production change
is requested here. The original §4.1 minimum GNU corpus asks for GPL/LGPL
versions and explicit `only`/`or-later` declarations; the eight top-source
cases meet the version-election portion. §4.4 prohibits inferring either
election from a generic copy of the terms. Because each official pair is
byte-identical, a body-only document can identify neither election, and this
implementation records its path as unrecognized instead of inventing an SPDX
expression. That fail-closed result is acceptable for the finite LICENSE-0
baseline evaluation; it is not a claim of family-level output or complete
LICENSE-1B/2C GNU document variation support. Other LICENSE-0 standard and
hardware cases still require their own review before gate acceptance.
