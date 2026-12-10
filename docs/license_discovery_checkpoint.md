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
