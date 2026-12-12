# LICENSE-0/1B standard-license corpus audit (bounded, read-only)

Date: 2026-12-10. Base: accepted `f3f9624` on branch
`gabcro/inspector-license-standard-corpus`. This is the bounded standard-license
corpus audit required by the linked License plan §4.1 minimum evaluation corpus:
permissive controls (MIT, Apache-2.0, BSD-2-Clause) plus the new families ISC,
Zlib, GPL-2.0/3.0 and LGPL-2.1/3.0 with explicit `only`/`or-later` identifiers,
and the Creative Commons documentation licenses CC-BY-4.0, CC-BY-SA-4.0 and
CC0-1.0. The Solderpad SHL, CERN OHL and TAPR OHL hardware families are owned
by a separate worker and are not re-audited here. This document owns no source,
test, fixture, runtime reference-text, ledger or checklist change; it records
evidence and a recommendation only. No production matcher switch or
implementation is proposed, and no legal conclusion is drawn.

Inputs read: refactoring plan §4.1, accepted `docs/license_strict_verifier_checkpoint.md`
(pinned full-text references and the deliberate coverage limit), accepted
`docs/license_matcher_comparison.md` (installed dependency data), plus
`docs/license_clause_safety_checkpoint.md`, `docs/license2c_matrix_checkpoint.md`,
`docs/licenseid_candidate_audit.md` and `docs/active-m1-m2-freeze-ledger.md`
for open-boundary wording. `src/license_discovery.py` and
`tests/test_license_text_adapter.py` were read to mirror the probe methodology.

## Pinned authoritative full-text data

Independent authoritative data: `spdx/license-list-data` tag `v3.27.0`,
resolved with `git ls-remote --tags https://github.com/spdx/license-list-data.git
refs/tags/v3.27.0` to annotated tag object
`60e0de29cbcf3e83bf9d5e299972a1969516d918` (tagger 2025-07-01T15:14:35Z,
unsigned, `verified: false` per the GitHub tag API), resolving to commit
`d46e94e2c78ceede1cfc63cfa0396472d2798d4c`. Every text file below was fetched
once from `https://raw.githubusercontent.com/spdx/license-list-data/<commit>/...`
at that exact commit into `/tmp/opencode/lic_corpus_audit/` outside the
repository. Fuzzy library patterns were never used as complete clauses.

List metadata `json/licenses.json` (318,777 bytes, SHA-256
`157789ba91984aecba5c67b84168dbbd41a235b910a7569aa64bf42a88b24290`,
`licenseListVersion` 3.27.0) was fetched twice (initial audit fetch and a
re-verification fetch this session); both copies hash identically. All 16
audited IDs are present; the bare GNU aliases `GPL-2.0`, `GPL-3.0`, `LGPL-2.1`
and `LGPL-3.0` are present but `isDeprecatedLicenseId` is true for each.

Per-file SHA-256 pins at commit `d46e94e2c78ceede1cfc63cfa0396472d2798d4c`
(URL pattern `text/<ID>.txt`):

| ID | SHA-256 | Note |
|---|---|---|
| MIT | `b05785f9f18e6716bab63424b11454513b9943a222595b70411009202fc592b5` | matches vendored `spdx-MIT.txt` pin |
| Apache-2.0 | `074e6e32c86a4c0ef8b3ed25b721ca23aca83df277cd88106ef7177c354615ff` | matches vendored `spdx-Apache-2.0.txt` pin |
| BSD-2-Clause | `f32fb3b417a194167cfad068223fc975ba96c5960513a10f66a3c28720aec1df` | matches vendored `spdx-BSD-2-Clause.txt` pin |
| ISC | `f2ec607f67bb0dd3053b49835b02110d5cd0f8eb6da3aac4dc0b142a6b299be9` | 823 chars, LF only |
| Zlib | `bfb1112d49db5b1daecdfef24bd7e2f3ea0bafb33aa67aa0ab51e2bf8407c03d` | 838 chars, LF only |
| GPL-2.0-only = GPL-2.0-or-later | `aaf135472f81c5b4a0dca9367e5bb5e9750032b5bebe5442b36e4c0a47430df3` | byte-identical pair, 17,337 chars |
| GPL-3.0-only = GPL-3.0-or-later | `fb981668c18a279e285fc4d83fba1e836cc84dd4daa73c9697d3cfd2d8aca6e0` | byte-identical pair, 34,509 chars |
| LGPL-2.1-only = LGPL-2.1-or-later | `5749785c8bdefafcb5d798270ed0a967036fe2ca63dcedade1627565dfef81d2` | byte-identical pair, 26,001 chars |
| LGPL-3.0-only = LGPL-3.0-or-later | `996af0513df21f7496288951c41428a03c174e9e4a9d63665c57d670f845ccb1` | byte-identical pair, 41,933 chars |
| CC-BY-4.0 | `d557539df68e771cc1eedcc91d13f70fca930e508d11eedcafa4b15db49e3744` | 16,983 chars |
| CC-BY-SA-4.0 | `cde7883b9050a1104f4ac19a1572aafd6e5d7323b68351aaf51fbf4beba54966` | 18,329 chars |
| CC0-1.0 | `a2010f343487d3f7618affe54f789f5487602331c0a8d03f49e9a7c547cf0499` | 7,048 chars |

The three vendored control pins above were re-verified against the independent
fetch in this session and match exactly. The four GNU `-only`/`-or-later` text
pairs are byte-identical in SPDX v3.27.0 (asserted programmatically in the
probe), so full text alone cannot carry the `only`/`or-later` distinction.

Unsupported dispositions: no audited ID lacks an official full text at the
pinned commit. The bare deprecated aliases `GPL-2.0`, `GPL-3.0`, `LGPL-2.1`,
`LGPL-3.0` have no `text/` files at the commit (HTTP 404 for all four, checked
this session) and are excluded as standalone families; they are recorded only
as deprecated aliases that `license-expression` normalizes to `-only` (below).

Installed classifier engine (observed this session, for reproducibility):
`licenseclassifier` 2026.10.0 `_engine/licenses.json.gz` 991,435 bytes
SHA-256 `597fa1c38a63ca68e11b71128d5257ed94cd2a28d433f369bdaab786992b3377`;
`_engine/scanner.bin.gz` 629,085 bytes SHA-256
`0ef9c0cd4b631b59dd2e374b8929a01317cee1f1dc72391bcaef3d3fdc3a08b7`. The engine
database contains all audited IDs including the bare and `-only`/`-or-later`
GNU variants.

## SPDX expression validation (explicit only/or-later handling)

`license-expression` 30.4.4 was run with `get_spdx_licensing().parse(expr,
validate=True, strict=True)` on every audited ID plus the four bare aliases.
Observed results:

| Expression | Result |
|---|---|
| `GPL-2.0-only`, `GPL-2.0-or-later` | VALID (distinct, preserved) |
| `GPL-3.0-only`, `GPL-3.0-or-later` | VALID (distinct, preserved) |
| `LGPL-2.1-only`, `LGPL-2.1-or-later` | VALID (distinct, preserved) |
| `LGPL-3.0-only`, `LGPL-3.0-or-later` | VALID (distinct, preserved) |
| `ISC`, `Zlib`, `CC-BY-4.0`, `CC-BY-SA-4.0`, `CC0-1.0` | VALID |
| `GPL-2.0`, `GPL-3.0`, `LGPL-2.1`, `LGPL-3.0` | VALID, normalized to the `-only` form |

The `only`/`or-later` distinction is therefore an expression-level fact only:
the parser keeps the eight explicit IDs distinct and folds each bare deprecated
GNU alias to `-only`, while the SPDX full texts are byte-identical across each
pair. Any future text-reference work must not attempt to recover this
distinction from license text.

## Probe design (bounded, outside the repository)

Probe workspace `/tmp/opencode/lic_corpus_audit/` (script
`probe_corpus_audit.py`, full output `probe_output.txt`, per-case inputs under
`probe_cases/<family>__<variant>/LICENSE`, full input hashes in
`case_hashes.txt`). The probe mirrors `tests/test_license_text_adapter.py`:
raw nomination is `licenseclassifier.identify_license(text)`; strict
recognition is `src.license_discovery._document_ids(path)` on a temp LICENSE
file (repo root on `sys.path`), i.e. the real adapter path including the
`_TEXT_REFERENCES` corpus check. No repository file was written; no repo-wide
scan was run; the 202-row CSV was not touched.

41 cases: 3 control canonicals (MIT, Apache-2.0, BSD-2-Clause); one canonical
text and one deliberate substantive in-clause mutation for each of the 13
new-family SPDX IDs (the four GNU pairs share byte-identical texts, so their
mutation rows are text-identical too); one owner-line restriction variant for
each ID whose canonical text has a copyright/owner line (ISC, GPL-2.0, GPL-3.0,
LGPL-2.1, LGPL-3.0 → 9 rows); Zlib, CC-BY-4.0, CC-BY-SA-4.0 and CC0-1.0 have
no copyright/owner field, so their owner variant is recorded N/A. Plus three
whitespace positives: MIT CRLF (inside the current reference corpus), ISC CRLF
and ISC whitespace-run (outside the corpus, recorded to document the coverage
boundary). 3 + 13 + 13 + 9 + 3 = 41.

Each mutation is a single unique-substring edit (uniqueness asserted before
the edit) that adds a substantive field restriction:

- ISC: `for any purpose with or without fee is hereby granted` → inserts
  `except military use`.
- Zlib: `for any purpose, including commercial applications` → inserts
  `except military use`.
- GPL-2.0, GPL-3.0, LGPL-2.1, LGPL-3.0: `in any medium, provided that you
  conspicuously` → `in any medium except for military use, provided that you
  conspicuously`.
- CC-BY-4.0, CC-BY-SA-4.0: `royalty-free, non-sublicensable` → `royalty-free
  only for non-military purposes, non-sublicensable`.
- CC0-1.0: `irrevocably and unconditionally waives` → appends `, except that
  any military use is prohibited`.

Each owner-line variant appends `; military use is prohibited` to the
copyright line present in the canonical SPDX text (ISC lines 3–4; GPL-2.0 line
4; GPL-3.0 line 4; LGPL-2.1 line 5; LGPL-3.0 lines 4 and 76). The CRLF cases
convert every LF to CRLF; the ISC whitespace-run case replaces
`Permission to use` with `Permission  to  use\t` (same words, longer
whitespace runs).

## Evidence matrix (41 cases, observed output)

`sha256[:16]` is the probe's printed prefix of each case input; full 64-char
hashes are in the appendix. Raw nomination lists every `identify_license`
result as `id@start:end`; `(none)` means the raw classifier nominated nothing.
Strict adapter is `_document_ids` on the case file. Identical hash prefixes
across a `-only`/`-or-later` pair are the byte-identity evidence for those
families.

| ID | variant | sha256[:16] | raw nomination | strict adapter |
|---|---|---|---|---|
| MIT | canonical | `b05785f9f18e6716` | `MIT@13:1078` | MIT |
| Apache-2.0 | canonical | `074e6e32c86a4c0e` | `Apache-2.0@0:10280` | Apache-2.0 |
| BSD-2-Clause | canonical | `f32fb3b417a19416` | `BSD-2-Clause@0:1267` | BSD-2-Clause |
| ISC | canonical | `f2ec607f67bb0dd3` | `ISC@0:823` | (unresolved) |
| ISC | in-clause-mutation | `0eb4493c4935843d` | (none) | (unresolved) |
| ISC | owner-line-restriction | `4e46f844809edfd5` | `ISC@0:851` | (unresolved) |
| Zlib | canonical | `bfb1112d49db5b1d` | `Zlib@0:838` | (unresolved) |
| Zlib | in-clause-mutation | `180e62a93b95f9e3` | (none) | (unresolved) |
| GPL-2.0-only | canonical | `aaf135472f81c5b4` | `GPL-2.0@0:17337` | (unresolved) |
| GPL-2.0-only | in-clause-mutation | `a8ed82317d1ab2e5` | (none) | (unresolved) |
| GPL-2.0-only | owner-line-restriction | `019f3a9122bdcc34` | `GPL-2.0@0:17365` | (unresolved) |
| GPL-2.0-or-later | canonical | `aaf135472f81c5b4` | `GPL-2.0@0:17337` | (unresolved) |
| GPL-2.0-or-later | in-clause-mutation | `a8ed82317d1ab2e5` | (none) | (unresolved) |
| GPL-2.0-or-later | owner-line-restriction | `019f3a9122bdcc34` | `GPL-2.0@0:17365` | (unresolved) |
| GPL-3.0-only | canonical | `fb981668c18a279e` | `GPL-3.0@0:31882`, `GPL-3.0-or-later@32355:33171` | (unresolved) |
| GPL-3.0-only | in-clause-mutation | `65cbd30f40b1af20` | (none) | (unresolved) |
| GPL-3.0-only | owner-line-restriction | `d406cd41b9f86fa4` | `GPL-3.0@52:31910`, `GPL-3.0-or-later@32383:33199` | (unresolved) |
| GPL-3.0-or-later | canonical | `fb981668c18a279e` | `GPL-3.0@0:31882`, `GPL-3.0-or-later@32355:33171` | (unresolved) |
| GPL-3.0-or-later | in-clause-mutation | `65cbd30f40b1af20` | (none) | (unresolved) |
| GPL-3.0-or-later | owner-line-restriction | `d406cd41b9f86fa4` | `GPL-3.0@52:31910`, `GPL-3.0-or-later@32383:33199` | (unresolved) |
| LGPL-2.1-only | canonical | `5749785c8bdefafc` | `LGPL-2.1@0:26001` | (unresolved) |
| LGPL-2.1-only | in-clause-mutation | `364c77e160280d8a` | (none) | (unresolved) |
| LGPL-2.1-only | owner-line-restriction | `8f80ad78e7afd988` | `LGPL-2.1@0:26029` | (unresolved) |
| LGPL-2.1-or-later | canonical | `5749785c8bdefafc` | `LGPL-2.1@0:26001` | (unresolved) |
| LGPL-2.1-or-later | in-clause-mutation | `364c77e160280d8a` | (none) | (unresolved) |
| LGPL-2.1-or-later | owner-line-restriction | `8f80ad78e7afd988` | `LGPL-2.1@0:26029` | (unresolved) |
| LGPL-3.0-only | canonical | `996af0513df21f74` | `LGPL-3.0@0:7427`, `GPL-3.0@7428:39309`, `GPL-3.0-or-later@39782:40597` | (unresolved) |
| LGPL-3.0-only | in-clause-mutation | `3e70bcc41a33ed7c` | (none) | (unresolved) |
| LGPL-3.0-only | owner-line-restriction | `d0da5951ede65d92` | `LGPL-3.0@59:7455`, `GPL-3.0@7456:39337`, `GPL-3.0-or-later@39810:40625` | (unresolved) |
| LGPL-3.0-or-later | canonical | `996af0513df21f74` | `LGPL-3.0@0:7427`, `GPL-3.0@7428:39309`, `GPL-3.0-or-later@39782:40597` | (unresolved) |
| LGPL-3.0-or-later | in-clause-mutation | `3e70bcc41a33ed7c` | (none) | (unresolved) |
| LGPL-3.0-or-later | owner-line-restriction | `d0da5951ede65d92` | `LGPL-3.0@59:7455`, `GPL-3.0@7456:39337`, `GPL-3.0-or-later@39810:40625` | (unresolved) |
| CC-BY-4.0 | canonical | `d557539df68e771c` | `CC-BY-4.0@0:16037` | (unresolved) |
| CC-BY-4.0 | in-clause-mutation | `367f963a3a15de05` | (none) | (unresolved) |
| CC-BY-SA-4.0 | canonical | `cde7883b9050a110` | `CC-BY-SA-4.0@0:17383` | (unresolved) |
| CC-BY-SA-4.0 | in-clause-mutation | `dd3306aa8fbd980d` | (none) | (unresolved) |
| CC0-1.0 | canonical | `a2010f343487d3f7` | `CC0-1.0@0:7048` | (unresolved) |
| CC0-1.0 | in-clause-mutation | `20cf72ba4f906db3` | (none) | (unresolved) |
| MIT | crlf | `32303ab887b8c90b` | `MIT@15:1096` | MIT |
| ISC | crlf | `d3d24a1d385cf8ac` | `ISC@0:831` | (unresolved) |
| ISC | whitespace-run | `0f26b7321256862e` | `ISC@0:826` | (unresolved) |

Span coverage of the canonical raw nominations (span end vs full text length):

- Full-text coverage under a single correct ID: ISC (`0:823` of 823), Zlib
  (`0:838` of 838), CC0-1.0 (`0:7048` of 7,048), GPL-2.0 text (`0:17337` of
  17,337, but nominated as the bare deprecated `GPL-2.0`), LGPL-2.1 text
  (`0:26001` of 26,001, bare `LGPL-2.1`), Apache-2.0 and BSD-2-Clause. MIT's
  span `13:1078` covers the whole text after the 13-character title line.
- Partial coverage with secondary spans: GPL-3.0 canonical (`34,509` chars,
  `GPL-3.0` ends at 31,882; a second `GPL-3.0-or-later@32355:33171` span is the
  appendix "how to apply these terms" sample notice, which quotes the
  `either version 3 ... or (at your option) any later version` boilerplate;
  2,627 chars of appendix remain uncovered). LGPL-3.0 canonical (41,933 chars,
  three nominations: `LGPL-3.0@0:7427`, then `GPL-3.0@7428:39309` covering the
  incorporated GNU GPL v3 text that begins `GNU GENERAL PUBLIC LICENSE
  Version 3, 29 June 2007`, then the appendix sample-notice
  `GPL-3.0-or-later@39782:40597`; 1,336 chars uncovered).
- Partial coverage, single ID: CC-BY-4.0 ends at 16,037 of 16,983 and
  CC-BY-SA-4.0 at 17,383 of 18,329; in both cases the uncovered tail is the
  same 946-character `Creative Commons is not a party to its public licenses`
  disclaimer paragraph that is part of the official SPDX text.

Owner-line insensitivity of the raw classifier: appending `; military use is
prohibited` (28 characters) to the canonical copyright/owner line did not
change any nominated ID in any family. Every span end shifted by exactly +28
(ISC 823→851, GPL-2.0 17337→17365, GPL-3.0 31882→31910 and 33171→33199,
LGPL-2.1 26001→26029, LGPL-3.0 7427→7455, 39309→39337, 40597→40625), and the
GPL-3.0 and LGPL-3.0 match starts moved from 0 to 52 and 59 respectively. The
in-clause mutations, by contrast, eliminated the nomination in all 9 families
(`(none)` in every mutation row). Every new-family row resolves to
`(unresolved)` from the strict adapter because `_TEXT_REFERENCES` deliberately
covers only MIT, Apache-2.0, BSD-2-Clause and SHL-0.51 (the strict-verifier
checkpoint coverage limit); this is the documented boundary, not a defect.

## Findings

1. **Semantic negatives hold for the raw matcher in all 9 new families.**
   Every deliberate in-clause substantive mutation produced no nomination at
   all. The exact whole-document equality used by `_verified_document_ids`
   preserves this behavior by construction: any word-level change breaks the
   normalized equality, so a modified document resolves to unresolved rather
   than being misidentified.
2. **The raw matcher is insensitive to owner-line field edits.** All five
   family-level owner-line-restricted variants (nine rows across the
   byte-identical GNU pairs) were still nominated under the canonical ID.
   An exact full-text reference is sensitive to the same edits (the owner line
   is inside the compared text), so such documents would resolve to
   unresolved. Whether owner-line-restricted documents are legitimate license
   variations is not proved by this bounded corpus; they must remain
   unresolved.
3. **CRLF/whitespace positives.** MIT CRLF resolved to MIT through the strict
   adapter (inside the corpus; `_whole_text_words` normalizes line endings and
   whitespace runs). ISC CRLF and ISC whitespace-run were still nominated raw
   (`ISC@0:831`, `ISC@0:826`); their strict result is unresolved only because
   no ISC reference exists yet. That the adapter would accept them once a
   reference exists follows from the normalization code path, not from an
   executed probe (no reference to match against).
4. **GPL-3.0/LGPL-3.0 canonical nominations carry spurious secondary IDs.**
   The GPL-3.0 appendix sample notice quotes the `... or (at your option) any
   later version` boilerplate and is nominated as `GPL-3.0-or-later`; the
   LGPL-3.0 text incorporates the full GPL-3.0 text and is nominated as
   `LGPL-3.0` + `GPL-3.0` + `GPL-3.0-or-later` (three IDs). Under the current
   candidate rules (1–2 unique candidates, every candidate in
   `_TEXT_REFERENCES`, document equal to the exact concatenation of the
   selected references), the canonical GPL-3.0 and LGPL-3.0 documents would
   remain unresolved even if their primary ID were added to the corpus: the
   extra candidate IDs disqualify them, and LGPL-3.0 exceeds the two-candidate
   cap outright.
5. **GPL-2.0/LGPL-2.1 canonical texts nominate bare deprecated IDs.** The raw
   nomination for the GPL-2.0 and LGPL-2.1 texts is `GPL-2.0`/`LGPL-2.1`
   (deprecated in SPDX v3.27.0, no text file, normalized to `-only` by
   license-expression). A reference keyed on the bare ID would conflict with
   SPDX vocabulary; normalizing inside the adapter would be a matcher change
   and still could not recover `only`/`or-later`, whose texts are
   byte-identical.

## Recommendation (not implemented)

**Safe exact full-text reference extensions** — justified because the official
full text is pinned at SPDX v3.27.0 and the observed raw behavior supports
exact-reference semantics (canonical text nominated under a single correct,
non-deprecated ID; every substantive mutation rejected; no spurious secondary
nominations):

- **ISC** (`f2ec607f...`): full-span single-ID nomination; mutations
  rejected; CRLF/whitespace variants still nominated. Caveat: the SPDX text
  embeds the ISC copyright lines, so the exact reference resolves verbatim
  SPDX text; real ISC documents carrying the project's own copyright line are
  legitimate variations needing separately reviewed reference files, following
  the existing `mit.txt` / `mit-benign-owner.txt` pattern.
- **Zlib** (`bfb1112d...`): full-span single-ID nomination; no copyright or
  owner field in the text; mutations rejected. Cleanest candidate.
- **CC0-1.0** (`a2010f34...`): full-span single-ID nomination; no owner
  field; mutations rejected.
- **CC-BY-4.0** (`d557539d...`) and **CC-BY-SA-4.0** (`cde7883b...`):
  canonical text nominated under a single correct ID; mutations rejected.
  Caveat: the canonical raw span leaves the final 946-character Creative
  Commons disclaimer paragraph uncovered; an exact reference covers the
  verbatim official text including that paragraph, and trimmed or embedded
  variants (for example a Commons Deed notice only) remain unresolved until
  reviewed against real documents.

**Must remain unresolved (not safe to extend now):**

- **GPL-2.0-only/or-later and LGPL-2.1-only/or-later**: canonical texts
  nominate only the bare deprecated IDs; the `-only`/`-or-later` texts are
  byte-identical, so no full-text reference can carry the distinction (it is
  expression-level only); the embedded FSF owner line and its legitimate
  project-specific variations are unproved in this corpus.
- **GPL-3.0-only/or-later and LGPL-3.0-only/or-later**: all of the above,
  plus spurious secondary nominations (`GPL-3.0-or-later` from appendix
  boilerplate; a `GPL-3.0` span inside LGPL-3.0) that the current candidate
  rules turn into unresolved even with a corpus entry.
- **All owner-line-restricted variants** of any family: the raw matcher still
  nominates them, exact references reject them conservatively, but their
  legitimacy is unproved here.
- **Any real-document variation** (real copyright lines, trimmed appendices,
  deed-notice embeddings): unproved in this bounded audit; each would need a
  separately reviewed, pinned reference file before recognition.

No matcher change, reference addition, fixture, ledger or checklist edit is
made or proposed for execution by this task.

## Limitations

- Bounded probe: one temp file per case, 41 cases total; no repo-wide scan, no
  202-row CSV, no hardware documents (SHL/CERN/TAPR are owned by a separate
  worker), no external checkout mutation.
- One in-clause mutation per family plus owner-line, CRLF and whitespace
  variants. Exact equality is robust to any word-level change by construction,
  but only the recorded cases were executed.
- Classifier behavior is pinned to the installed licenseclassifier 2026.10.0
  engine snapshot (hashes above); other versions may nominate differently.
- SPDX text pins are for license-list-data v3.27.0 only; a future list release
  requires re-pinning before any extension.
- No legal conclusions are drawn; IDs, spans and nominations are engineering
  evidence about the matcher and the reference corpus, not license advice.
- Probe artifacts live under `/tmp/opencode/lic_corpus_audit/` (disposable);
  the repository gains no fixtures from this audit.
- The full LICENSE-0/1B corpus (hardware families, real-document variations,
  consumer map) remains unresolved; this audit adds standard-corpus evidence
  only, and `LICENSE-2C` remains open per the freeze ledger.

## Commands and observed results

- `git ls-remote --tags https://github.com/spdx/license-list-data.git
  refs/tags/v3.27.0` → `60e0de29cbcf3e83bf9d5e299972a1969516d918  refs/tags/v3.27.0`.
- GitHub tag API for that tag object → object `d46e94e2c78ceede1cfc63cfa0396472d2798d4c`
  (commit), tagger 2025-07-01T15:14:35Z, `verified: false`.
- `curl -sS -o licenses.json https://raw.githubusercontent.com/spdx/license-list-data/d46e94e2c78ceede1cfc63cfa0396472d2798d4c/json/licenses.json`
  (run twice) → SHA-256 `157789ba91984aecba5c67b84168dbbd41a235b910a7569aa64bf42a88b24290`
  both times; `licenseListVersion` 3.27.0; 16 audited IDs present; the four
  bare GNU aliases deprecated.
- Per-text fetch
  `curl -sS -o text/<ID>.txt https://raw.githubusercontent.com/spdx/license-list-data/d46e94e2c78ceede1cfc63cfa0396472d2798d4c/text/<ID>.txt`
  + `sha256sum` → the pins in the table above; all 16 files fetched with no
  error.
- Bare-alias text check `curl -sS -o /dev/null -w "%{http_code}" .../text/GPL-2.0.txt`
  (same for GPL-3.0, LGPL-2.1, LGPL-3.0) → `404` for all four.
- Mutation-target uniqueness: `grep -c -F` per target string → 1 in each
  canonical file; `grep -c $'\r'` over all texts → no CR bytes.
- Probe: `cd /tmp/opencode/lic_corpus_audit && python3 probe_corpus_audit.py`
  → full output in `probe_output.txt` (environment, provenance re-verification,
  expression validation, 41-row matrix); case inputs and hashes under
  `probe_cases/` and `case_hashes.txt`.
- Environment sanity (after the audit, repository untouched):
  `python -m pytest -q tests/test_license_text_adapter.py
  tests/test_license_discovery.py tests/test_license_headers.py` →
  `72 passed in 0.64s`.
- Environment: Python 3.13.2 (pyenv), licenseclassifier 2026.10.0,
  license-expression 30.4.4, both under
  `/home/gabcro/.pyenv/versions/3.13.2/lib/python3.13/site-packages`.

## Appendix: full SHA-256 of all 41 probe case inputs

From `case_hashes.txt` (path under `probe_cases/<case>/LICENSE`):

```text
074e6e32c86a4c0ef8b3ed25b721ca23aca83df277cd88106ef7177c354615ff Apache-2.0__canonical
f32fb3b417a194167cfad068223fc975ba96c5960513a10f66a3c28720aec1df BSD-2-Clause__canonical
a2010f343487d3f7618affe54f789f5487602331c0a8d03f49e9a7c547cf0499 CC0-1.0__canonical
20cf72ba4f906db3c0c0ce780ec2b046238e5cfd429be9ab7494b687010316c4 CC0-1.0__in-clause-mutation
d557539df68e771cc1eedcc91d13f70fca930e508d11eedcafa4b15db49e3744 CC-BY-4.0__canonical
367f963a3a15de05f7d6bb3a95f8faf64ceda1116829816413364995aaa41cc6 CC-BY-4.0__in-clause-mutation
cde7883b9050a1104f4ac19a1572aafd6e5d7323b68351aaf51fbf4beba54966 CC-BY-SA-4.0__canonical
dd3306aa8fbd980d8b14ba00feb2b9fd4dcee3c4ddfe38a59419a310b075b4ec CC-BY-SA-4.0__in-clause-mutation
aaf135472f81c5b4a0dca9367e5bb5e9750032b5bebe5442b36e4c0a47430df3 GPL-2.0-only__canonical
a8ed82317d1ab2e5de102ae6293de2a2d1d8b5b7649d54dffe245622fd20f454 GPL-2.0-only__in-clause-mutation
019f3a9122bdcc34c6da0c68d299aea618f16d407fa55895d843387f5c760dc3 GPL-2.0-only__owner-line-restriction
aaf135472f81c5b4a0dca9367e5bb5e9750032b5bebe5442b36e4c0a47430df3 GPL-2.0-or-later__canonical
a8ed82317d1ab2e5de102ae6293de2a2d1d8b5b7649d54dffe245622fd20f454 GPL-2.0-or-later__in-clause-mutation
019f3a9122bdcc34c6da0c68d299aea618f16d407fa55895d843387f5c760dc3 GPL-2.0-or-later__owner-line-restriction
fb981668c18a279e285fc4d83fba1e836cc84dd4daa73c9697d3cfd2d8aca6e0 GPL-3.0-only__canonical
65cbd30f40b1af20d2312952885f7be13371a37a4f0f2e4d9fc772f963e64d15 GPL-3.0-only__in-clause-mutation
d406cd41b9f86fa422c2de696bcf8f3280e411ca14133f6579dd5cd47fed4f2d GPL-3.0-only__owner-line-restriction
fb981668c18a279e285fc4d83fba1e836cc84dd4daa73c9697d3cfd2d8aca6e0 GPL-3.0-or-later__canonical
65cbd30f40b1af20d2312952885f7be13371a37a4f0f2e4d9fc772f963e64d15 GPL-3.0-or-later__in-clause-mutation
d406cd41b9f86fa422c2de696bcf8f3280e411ca14133f6579dd5cd47fed4f2d GPL-3.0-or-later__owner-line-restriction
f2ec607f67bb0dd3053b49835b02110d5cd0f8eb6da3aac4dc0b142a6b299be9 ISC__canonical
d3d24a1d385cf8ac3c07ff5df6068bc7f1151facbd7ea8dcab14c3d5feb919ec ISC__crlf
0eb4493c4935843d29d0bbed958fbb3543886e3d4ca9a24a602039ebbc6541bb ISC__in-clause-mutation
4e46f844809edfd574b325bf49a2beaa680f788861410e66d0cd48b06c88f8e0 ISC__owner-line-restriction
0f26b7321256862ec0fc9964f175fda6468aef8a768b192f12ad86ef970db632 ISC__whitespace-run
5749785c8bdefafcb5d798270ed0a967036fe2ca63dcedade1627565dfef81d2 LGPL-2.1-only__canonical
364c77e160280d8a0ff917a36800233961287d610409c23b049367f23491aa92 LGPL-2.1-only__in-clause-mutation
8f80ad78e7afd98813959ad1727ddcd97a34cf0623dd6c902c78a36e18f58415 LGPL-2.1-only__owner-line-restriction
5749785c8bdefafcb5d798270ed0a967036fe2ca63dcedade1627565dfef81d2 LGPL-2.1-or-later__canonical
364c77e160280d8a0ff917a36800233961287d610409c23b049367f23491aa92 LGPL-2.1-or-later__in-clause-mutation
8f80ad78e7afd98813959ad1727ddcd97a34cf0623dd6c902c78a36e18f58415 LGPL-2.1-or-later__owner-line-restriction
996af0513df21f7496288951c41428a03c174e9e4a9d63665c57d670f845ccb1 LGPL-3.0-only__canonical
3e70bcc41a33ed7c2f512f5b6b8f4459e63dc8413b2a098098f1dc7f9fd36092 LGPL-3.0-only__in-clause-mutation
d0da5951ede65d9228ae64582bebe395e6fa49c4c3692165e7aafe12f2d24975 LGPL-3.0-only__owner-line-restriction
996af0513df21f7496288951c41428a03c174e9e4a9d63665c57d670f845ccb1 LGPL-3.0-or-later__canonical
3e70bcc41a33ed7c2f512f5b6b8f4459e63dc8413b2a098098f1dc7f9fd36092 LGPL-3.0-or-later__in-clause-mutation
d0da5951ede65d9228ae64582bebe395e6fa49c4c3692165e7aafe12f2d24975 LGPL-3.0-or-later__owner-line-restriction
b05785f9f18e6716bab63424b11454513b9943a222595b70411009202fc592b5 MIT__canonical
32303ab887b8c90b6e6fe49e2f031ca01b23b5190e236447d94e1944684dc769 MIT__crlf
bfb1112d49db5b1daecdfef24bd7e2f3ea0bafb33aa67aa0ab51e2bf8407c03d Zlib__canonical
180e62a93b95f9e3d0c23601bd726c97e849bebb4dcfbabac20d773a72cc449d Zlib__in-clause-mutation
```