# Static License checkpoints

## Initial scope

`src/license_discovery.py` replaces the prototype's external `find` and
handwritten text recognition in the neutral static path. It traverses license
documents in stable order without following repository symlinks, parses an
explicit top-source SPDX expression with `license-expression==30.4.4`, and
recognizes license texts with the offline bundled corpus in
`licenseclassifier==2026.10.0`. A top-source declaration takes precedence over
a component or repository document. Conflicting same-tier evidence stays
ambiguous. Additional recognized repository licenses are reported separately
and do not become processor-license claims.

The bounded static runner is `scripts/inspect_static.py`; it emits one report
with both HDL and License results for `scripts/compare_reference_csv.py`. On
the pinned published ibex config and checkout revision documented in
`docs/neutral_input_checkpoint.md`, its top-source SPDX declaration resolved
to `Apache-2.0`. The reference CSV comparison for that one static-only report
was **two matches (HDL and license), zero discrepancies, three unavailable
reviewed fields and seven unreviewed new fields**. The other license inventory
contained three distinct expressions. This is not legal attribution or a
simulation result.

## LICENSE 2A configured source headers

Inspector scans the leading comments of configured original sources and
the selected simulation closure. It deduplicates paths for analysis and
scans the uniquely declared processor top before other configured paths.
Supported forms include Verilog/SystemVerilog comments, VHDL line comments,
Scala and Bluespec comments, and Python `#` comments. Matching stops when
code begins. A tag in a string or an incidental mention in documentation
does not contribute a declaration.

The scan covers up to 512 configured paths, with a 16 KiB and 100-line
limit per file. Reports group expressions with configured roles, a bounded
sample of paths, and counts of malformed or unreadable headers. Missing
prepared files and scan limits mark coverage incomplete. Repeated markers
are deduplicated. Distinct valid markers remain separate expressions, and
explicit SPDX conjunctions, alternatives and exceptions remain intact.
An incomplete top header retains known tags in the inventory without
selecting a main license from that header.

Only the uniquely identified direct processor top supplies source-header
evidence for the main license in this checkpoint. Other configured sources
contribute to the inventory, including original generator sources and
simulation dependencies. Existing component and repository document
fallbacks remain available. `license_evidence` identifies the selected
source or document, its scope, and the verified source revision.

The static-only command checks `--source-revision` against HEAD in a Git
checkout. It uses the caller's supplied revision for a prepared archive or
a synthetic fixture without Git metadata, and validates any authored pin.

### Pinned comparison

The four inputs used the published Ibex neutral document and temporary
neutral v1.1 projections of the VexRiscv, CV32E40X and NEORV32 RV-Bench inputs
at `bc479527debe00bee704f16a86b2ae739114adad`. The projections preserved the
checkout folders, top names, configured original paths, selected
simulation paths and include paths. Each projection pinned its checkout HEAD.

| Config | Source pin | Main license and evidence |
| --- | --- | --- |
| Ibex | `19592a1fc7ba7e85427906cd4d86b8356b91a45d` | Apache-2.0 from `rtl/ibex_top.sv` |
| VexRiscv | `2130484fe93c04edc0f17a4991108fdef9db89b3` | MIT inferred from `LICENSE`. Its configured `PmpPluginNapot.scala` header contributes separate authored-source evidence. |
| CV32E40X | `d952cd63bc1b4eb58cd893c28ef8283c781e345e` | SHL-0.51 inferred from `LICENSE`. Apache-2.0 from `rtl/cv32e40x_csr.sv` enters the inventory. |
| NEORV32 | `352535060d629fe2d268020e85b7959b83774581` | BSD-3-Clause from the padded SPDX tag in `rtl/core/neorv32_cpu.vhd`. The baseline treated the trailing banner decoration as part of the expression. |

The comparison used the normal neutral CLI with an empty wrapper directory,
so all four reports were static. Verilator 5.054 provided frontend identity
and the installed license libraries were `license-expression==30.4.4` and
`licenseclassifier==2026.10.0`.

```sh
python src/main.py --input-format neutral --frontend verilator -b \
  -d /path/to/RV-Bench/cores -c /path/to/neutral-fixtures \
  -t /path/to/empty-wrapper-directory -o /path/to/reports
python scripts/compare_reference_csv.py --reports-dir /path/to/reports \
  --configs ibex VexRiscv cv32e40x neorv32
```

On `830c715`, the comparator recorded seven matches and thirteen unavailable
fields. This checkpoint adds the NEORV32 license match. It records eight
matches, zero discrepancies, twelve unavailable dynamic fields and
twenty-eight unreviewed fields across four of the 202 reference rows.
The comparison did not change the reference or run processor simulations.

## LICENSE 2A README evidence

Inspector now checks only conventional README filenames at the repository
root and on the uniquely declared processor top's ancestor chain. It reads at
most 16 candidate paths, 64 KiB and 400 lines per file, without walking other
repository directories. It recognizes standalone SPDX or `License:` notices,
explicit `this project/software/code is licensed under ...` notices, and a
small set of standalone license names within Markdown or reStructuredText
licensing sections. SPDX expressions are validated against the installed
offline SPDX list. Incidental mentions and other component READMEs are not
processor evidence.

`license_evidence.readme_sections` records each recognized expression with
its path, notice method, section and scope hint. Relevant sections without a
recognized notice and invalid explicit notices have `unresolved` status.
Unreadable or truncated files and path limits are reported. A single
expression in the closest scoped README can be inferred as the main license
only when neither a top-source declaration nor a recognized scoped license
document supplies one. Same-scope README conflicts remain ambiguous. README
expressions from other scanned scopes remain in `other_licenses`; this is
evidence collection, not a configuration applicability ruling.

The three focused synthetic fixtures cover a relevant licensing section,
incidental and unrelated README mentions, unresolved sections, ancestor
scope, same-scope conflict, and document precedence. The existing license
discovery tests also pass. No pinned checkout was available for a new report;
the four previously pinned main-license selections retain their stronger
header or document evidence, so this slice does not call for a broad CSV
comparison. The configuration-aware applicability and conflict
policies in 2B and 2C, modified-license and hardware-license corpus checks,
legacy `license_types` integration, and 3B collection evaluation are
separate gates.

## LICENSE 2A repository header inventory

The final 2A slice completes the header-only inventory. After the configured
scan, Inspector walks the prepared checkout once more and reads the leading
comments of supported source kinds that the configuration does not claim,
reusing the same bounded `read_source_header` reader. The configuration claims
the effective `source_files` and `rtl_files` lists, every `language_overrides`
key, and the uniquely declared top. A file declared in the document but
excluded from a stage is absent from those effective lists, so its header is
now inventoried as unconfigured repository evidence; the focused configured
dependency fixture records that change.

The walk is deterministic and bounded. It prunes the same directories as
document discovery (`.git`, `.cache`, `__pycache__`, `build`, `sim_build`,
`node_modules`), never follows symlinked directories or files, and counts each
encountered link so coverage reports incomplete. The traversal itself is
bounded: at most 4096 directory entries (visited directories plus their files)
are walked in sorted order, and exceeding that budget stops the walk at the
fixed sorted point, reporting `traversal_limit_reached` and marking coverage
incomplete. At most 512 unconfigured candidates are read in sorted walk order;
each read keeps the configured 16 KiB and 100-line per-file limits, bounding
the slice's total bytes at the path cap times 16 KiB. Expression evidence stays
compact: at most 64 expressions and 16 sample paths each.

`license_evidence.repository_headers` records scanned and expression counts,
per-expression path samples with the single role `repository_unconfigured`,
invalid-header and read-error counts, symlink and skipped-path counts, the
traversal-limit flag and visited-entry count, and its own `scan_complete`
diagnostic, which feeds the top-level `scan_complete`.
These expressions enter `other_licenses` only. They never select or compete
for a main license, and the top-source, document and README precedence and all
configured evidence counts are unchanged.

Three focused fixtures cover an unconfigured header-only license entering the
inventory without main promotion; pruned, symlinked and candidate-limit paths
being handled conservatively; and the traversal-entry budget stopping the walk
at a deterministic sorted point with incomplete coverage; the existing license
discovery and header tests pass without further changes. The pinned comparison
was not rerun: the
202-row comparator reads only `main_license`, every pinned main selection
still comes from its stronger top or document evidence, and this slice adds no
main candidate. Any rerun would remain static evidence; a repository-wide
rerun could grow `other_licenses` but would not move a CSV field. This is
still evidence collection, not legal attribution, and the 2B/2C applicability
policies, modified-license and hardware-license corpus checks, legacy
`license_types` integration, and 3B collection evaluation remain separate
gates.

## LICENSE 2B configuration-aware evidence scope

The 2A pipeline scoped documents and READMEs only through a uniquely declared
top source path. When the top was absent or ambiguous, a configuration's
component-level documents and READMEs were ignored and every configuration of
a monorepo collapsed onto the repository-root evidence. 2B resolves the
evidence scope from the configuration itself, so two configurations of one
synthetic monorepo each select their own scoped evidence sets.

Scope resolution is deterministic and uses one precedence. A uniquely declared
top source path (relative and not parent-escaping) anchors the scope on its
ancestor chain, recorded as basis `top_declaration`. Without such a top, the
deepest directory shared by every configured original source — falling back to
the selected simulation closure only when no original sources are declared —
anchors the scope, recorded as basis `configured_sources`. When configured
sources diverge, for example a component plus vendor dependencies, the shared
directory widens back to the repository root, basis `repository`, with no
anchor. No path count or file count ever selects a scope: a vendor-heavy
dependency set cannot vote for a component, and divergence only widens the
scope. Absolute and parent-escaping paths are skipped, matching the existing
header and document guards.

The resolved scope feeds the two scoped readers without changing their
bounded behavior. Document scoping walks the anchor chain root first and lets
the closest directory holding a license document take precedence over the
repository-root document; same-tier conflicts remain ambiguous. The README
scan reads the same fixed README name set on every ancestor of the anchor
chain, then the root. The evidence schema keeps its existing keys and adds
two diagnostics: `scope_basis` (`top_declaration`, `configured_sources` or
`repository`) and `scope_directories` (the anchor directory, empty for a
repository scope). `main_license`, `other_licenses`, `scope` and the
top-source, document and README precedence are unchanged, and repository
headers remain inventory only.

Missing and generated prepared paths stay honest. When configured paths are
declared but files are missing — reached through the fallback-source path
because contract loading rejects missing files — the declared paths still
anchor the component scope, the header scan reports the missing reads, and
`scan_complete` stays false. A generated-style closure without originals keeps
the bounded scan, resolves its scope from the configured paths, and yields no
main license when no document or readable header exists; nothing is invented.

Three focused fixtures cover two configurations of one monorepo selecting
distinct scoped evidence sets including deterministic reruns; a configuration
without a declared top scoping to its component, while adding four vendor
dependency files with their own document widens the scope to the repository
with the vendor license only in `other_licenses`; and missing plus generated
prepared paths producing partial, never invented, evidence. The existing
license discovery, header and neutral-workflow tests pass unchanged. The four
pinned configs (ibex, VexRiscv, cv32e40x, neorv32) were regenerated before and
after the change and their full label JSONs were compared leaf by leaf: the
only differences are the two new diagnostic fields, every pinned
`main_license`, `other_licenses`, method, status, path and `scan_complete`
value is identical, and the 202-row comparator — which reads only
`main_license` — was therefore not rerun. This remains evidence scoping, not
legal attribution, and the 2C applicability policies, modified-license and
hardware-license corpus checks, legacy `license_types` integration, and 3B
collection evaluation remain separate gates.

## LICENSE 2C deterministic classification

The main-license tiers for the evidence currently collected are: a valid,
unique SPDX expression in the reliably identified top source; recognized
license documents in the closest directory on the configured scope chain;
then an explicit notice or licensing section in the closest relevant README
on that chain. A component directory outranks its ancestors, and a root
document outranks a root README. Configured non-top headers, unrelated
component documents, and unconfigured repository headers are inventory only.
No file count or majority vote changes the tier or chooses among candidates.

Within the selected tier, repeated identical expressions deduplicate. Two
distinct expressions in separate top markers, same-directory documents, or
same-directory README notices leave `main_license` null with `ambiguous`
status and sorted `license_evidence.main_candidates`. An explicit SPDX
`OR`, `AND`, or `WITH` expression remains one expression. Recognized
expressions from other evidence enter sorted, deduplicated `other_licenses`,
excluding the selected main expression. An invalid or incomplete top header
stays ambiguous rather than promoting a weaker declaration.

Document presence fixes the nearest applicable document directory even if
the text cannot be recognized or read. A recognized document at that same
directory can still provide an inferred main license; unreadable paths mark
`scan_complete` false and unrecognized paths appear in
`license_evidence.unrecognized_paths`. With no recognized document, a valid
README notice at the unresolved document's directory or deeper may supply an
inferred main. A README in an ancestor directory cannot bypass an unresolved
component document; its expression remains in `other_licenses`. When there is
no closer document, the root README remains a valid fallback. If no usable
expression is found, relevant unrecognized documents or README notices yield
`unrecognized`; a checkout without relevant licensing evidence yields
`undetected`. Unrelated vendor documents stay in the other-license inventory
and do not turn an otherwise empty processor result into `unrecognized`.

The focused parameterized matrix covers root document conflict, explicit
`OR`/`AND`/`WITH`, scoped README conflict, and no evidence. Existing tests
cover top marker conflict, document and README precedence, header-only
inventory, two configurations of a monorepo, vendor-heavy scope widening,
and missing/generated sources. A focused regression also covers both
unrecognized and unreadable component `COPYING` files with a root README,
same-component README resolution, and the root README fallback after removing
the component evidence. The license discovery and source-header suite
passes with `python -m pytest -q tests/test_license_discovery.py
tests/test_license_headers.py` (60 passed). No pinned `main_license` changes:
Ibex and NEORV32 still use their stronger top declarations, while VexRiscv
and CV32E40X still use the recognized root document, so the 202-row
comparator was not rerun. This is static evidence classification, not a
simulation or waveform result. Recognition of substantively modified license
text remains a separate License 1 corpus/matcher gate.

## LICENSE 1B pinned text and expression corpus

The installed offline libraries are `licenseclassifier==2026.10.0` and
`license-expression==30.4.4`. A focused corpus in
`tests/test_license_text_adapter.py` pins canonical MIT, Apache-2.0 and
BSD-2-Clause texts, two independent matched texts, unrelated prose, and MIT
with a new prohibition appended or inserted. The raw classifier reports MIT
for the appended restriction because its near-complete MIT region still exceeds
the default coverage threshold. The document adapter now checks text outside
every returned match and accepts only an exact SPDX-ID license title before
the first match, whitespace between matches, or an exact end-of-terms marker
after the last match. Appended restrictions beginning `Copyright restrictions:`
or ending in `license` are also rejected. The inserted restriction is
unrecognized by the library. The classifier can back-fill a match from a
preceding `copyright` token, so the adapter also rejects a matched region
whose first line is non-notice copyright prose, including the exact
`Copyright restrictions: No commercial use.` counterexample. This narrow
metadata check does not inspect arbitrary semantic changes within matched
license wording or a well-formed copyright notice; those still need review.

The existing discovery corpus validates and preserves explicit `MIT OR
Apache-2.0`, `MIT AND Apache-2.0`, and `Apache-2.0 WITH SHL-2.1` declarations
as single expressions. Independent matched texts remain separate IDs, with no
invented operator. Unknown prose yields no ID. The focused command is
`python -m pytest -q tests/test_license_text_adapter.py
tests/test_license_discovery.py` (33 passed). On the pinned checkout documents,
VexRiscv still identifies MIT and CV32E40X still identifies SHL-0.51;
Ibex and NEORV32 retain their top-source SPDX selections. No pinned
`main_license` changed, so the 202-row CSV comparison was not rerun. These
are static recognition results, not dynamic characterization or legal review.
