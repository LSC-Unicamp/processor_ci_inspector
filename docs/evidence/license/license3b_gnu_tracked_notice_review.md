# GNU project election review at pinned revisions

Date: 2026-12-11. This follow-up to `license3b_gnu_election_recheck.md`
searches every tracked UTF-8 text file up to 2 MB in the 11 pinned GNU
project checkouts. `scripts/audit_gnu_tracked_notices.py` verifies the
configuration digest and source HEAD, inventories root license-document
digests, and records each non-root-body notice hit in
`license3b_gnu_tracked_notices.json`. Every source HEAD equals the frozen
`license3b_dispositions.csv` row. The command was:

```sh
PYTHONDONTWRITEBYTECODE=1 python scripts/audit_gnu_tracked_notices.py \
  --base /home/gabcro/Code/Processor_CI/RV-Bench \
  --output docs/license3b_gnu_tracked_notices.json
```

The inventory covers 3,223 readable text files out of 3,373 tracked paths.
The 150 skipped paths are named with reasons in the JSON: 127 are not UTF-8
text, 18 exceed 2 MB, four are symlinks or non-regular files, and one contains
a NUL byte. Authored PDFs in SprintRV, arRISCado, phoeniX and riscv-proc were
checked with `pdftotext`; the riscv-proc DOCX and presentation were checked
through their document XML. The large Fuxi vendor-IP XML files had no `GPL`,
`GNU`, `SPDX-License-Identifier`, or `or ... later` byte hit. Upstream RISC-V
reference PDFs, images, physical-design artifacts and VCDs were not treated
as project declarations. Three configured generated inputs are absent, as
the earlier selected-source report records.

The non-root-body candidates are four Apache-2.0 headers in SprintRV
test/link components, one Apache-2.0 SRAM header and six unrelated simulator
version references in nucleusrv, and the two root README shorthand notices:
phoeniX says “GNU V3.0 license”; Fuxi says “License GPLv3.” The pinned
phoeniX `Documents/phoeniX_Documentation/phoeniX_Introduction.pdf` (SHA-256
`b9464714d45c91156249386a06732e1dcfbb1801732e3ff8a19114f1602c392f`)
also says “license GPL-3.0” and repeats the GNU V3.0 shorthand for the
processor platform. None elect `GPL-3.0-only` or `GPL-3.0-or-later`. The
generic “or any later
version” language in root GPL/LGPL license bodies and their application
appendices does not elect a version for these projects. No other scanned
tracked text contains a project-scoped explicit only/or-later notice.
SPDX distinguishes `GPL-3.0-only` from `GPL-3.0-or-later` by the work's
license notice, and explains that the full license's appendix is an example
of how to apply terms, not itself a project election:
<https://spdx.org/licenses/GPL-3.0-only.html>.

**Disposition:** zero safe new main selections. All 11 GNU rows retain a
null main under the accepted 17-row unresolved policy. The historical raw
comparison remains 130/173 agreements, 26 selected source-backed audit
disagreements and 17 intentional null mains. A pinned processor-scoped
declaration, or a prepared generated input with such a notice, could reopen
an individual row. An audit label, a third-party component header, or the
generic GPL/LGPL text cannot do so.
