# LICENSE-3B Risco family role and scope review

Date: 2026-12-10. Read-only follow-up to the fixed 34-row scope class report
`docs/license3b_scope_class_review.md`, restricted to six supported configs:
Baby-Risco-5, Risco-5, Grande-Risco-5, Grande-Risco-5_complete,
Grande-Risco-5_max and Grande-Risco-5_min. The independent audit
`/home/gabcro/Code/Processor_CI/license_audit.csv` has SHA-256
`c502f09cf14834213fdb0f85f8c5fd28dc4d8abcca442f0b8a0b82d63ea096a6`
and cites all three root documents for each checkout. The earlier source
identity verifier `8d83db6` found identical cited bytes in survey and current
trees; this review also checked each current file and source HEAD. No upstream
files or Inspector production code were changed.

| Checkout / configs | HEAD | README bytes SHA-256 | Root document bytes SHA-256 |
| --- | --- | --- | --- |
| Baby-Risco-5 / one config | `d1528b789bbc314b9b6410f4d142c16c1653387d` | `README.md` `4666053430ea3a208f0010c96c406236490fb71643fbcd13ad35be2df2705394` | `LICENSE` `548ac8343222ee991a06eeabfee0a1010a9bb229343c061819a319f98743090f`; `LICENSE-CC` `0eb022222f7a20fabfcb24943180ba034f9ae66ac59fb0699d97f6703e049a8e`; `LICENSE-MIT` `904759378bad179456f24cfddca0b537a58a06ec09114cbf3bdac72818371092` |
| Risco-5 / one config | `12a570c7124f5f78f2c9513248f8e6bd85137068` | `README.md` `20d2bd86f7fffc4fa9168655e78106da0826460d1dd18581dd3a0393df26ab7e`; `README_pt.md` `6488f75a831c57dd56b06f47079d9c8e9d07962b6e8ea54b6a236609817fedc2` | Same `LICENSE`, `LICENSE-CC` and `LICENSE-MIT` bytes as Baby-Risco-5 |
| Grande-Risco-5 / four configs | `81a6084117741fd99558be7c4d5be4d24692194d` | `README.md` `c81505e790bf77675c7e9832bf578e831a3481447b98d67de3dfadc95039a7ed`; `README_pt.md` `56b272c68a58d1910b3e3c6c4781a501c97a3c192b464d87f81806be91eebea7` | Same `LICENSE` and `LICENSE-CC` bytes as Baby-Risco-5; `LICENSE-MIT` `c58649e6342303b635cefe18d8d2d396da5f11d72da1437020784d42d30ce098` |

All three README introductions describe a RISC-V processor. Their licensing
sections link the project to root `LICENSE` as CERN-OHL-P-2.0, software to
`LICENSE-MIT` as MIT, and documentation to `LICENSE-CC` as CC BY-SA 4.0.
Risco-5 and Grande-Risco-5 also have Portuguese READMEs with the same role
distinction. Thus the notice is scoped and explicit; it is not three
interchangeable processor licenses. The independent audit's CERN main ID is
plausible from this assignment, but the current Inspector evidence model
cannot express that assignment or verify it as a main selection.

The current `_readme_evidence` accepts a single SPDX expression from a bounded
notice line. The linked English line is a multi-role sentence and becomes one
unresolved entry; the Portuguese file is outside its fixed README name list.
`_documents` finds all three root documents at the same tier. The current
`_document_ids` rejects their full texts. Compared word-for-word with the
pinned SPDX references, the root CERN text has six edits including changed
grammar in conditions 3.1 and a licence/license spelling; the CC document has
many typographic and structural differences; the MIT document fills its owner
line. This review did not certify every change as a benign variation or add
any of these documents as a strict reference.

The bounded scope-model probe copied the pinned Risco-5 README and three root
files into a temporary checkout with a single processor RTL file. Actual
`discover_licenses` returned `main_license=null`, `unrecognized` and
`unrecognized_readme_notice`. A test-only override that attributed the three
complete files their stated IDs returned `main_license=null`, `ambiguous`,
`conflicting_scoped_documents`, with candidates CC-BY-SA-4.0,
CERN-OHL-P-2.0 and MIT. As a negative role control, replacing the README
with “This project is licensed under MIT” left the same ambiguous result.
The current selection treats all recognized root files as peer candidates;
`other_licenses` carries IDs without software/documentation roles. Selecting
root `LICENSE` by filename or promoting the README's first named ID would
therefore erase a real role conflict and could misclassify the negative case.

Reproducible core probe:

```python
from pathlib import Path
from shutil import copy2
from tempfile import TemporaryDirectory
from unittest.mock import patch
from src.license_discovery import discover_licenses

source = Path('/home/gabcro/Code/Processor_CI/RV-Bench/cores/Risco-5')
with TemporaryDirectory() as temporary:
    root = Path(temporary)
    (root / 'rtl').mkdir()
    (root / 'rtl/Core.v').write_text('module Core; endmodule\n')
    for name in ('LICENSE', 'LICENSE-CC', 'LICENSE-MIT', 'README.md'):
        copy2(source / name, root / name)
    arguments = {'fallback_sources': {'rtl_files': ['rtl/Core.v']}}
    actual = discover_licenses(root, None, **arguments)
    assert actual['main_license'] is None
    assert actual['license_evidence']['method'] == 'unrecognized_readme_notice'
    ids = {'LICENSE': 'CERN-OHL-P-2.0', 'LICENSE-CC': 'CC-BY-SA-4.0',
           'LICENSE-MIT': 'MIT'}
    with patch('src.license_discovery._document_ids',
               side_effect=lambda path: [ids[path.name]] if path.name in ids else []):
        recognized = discover_licenses(root, None, **arguments)
        assert recognized['main_license'] is None
        assert recognized['license_evidence']['method'] == 'conflicting_scoped_documents'
        (root / 'README.md').write_text('## License\nThis project is licensed under MIT.\n')
        swapped = discover_licenses(root, None, **arguments)
        assert swapped['main_license'] is None
        assert swapped['license_evidence']['method'] == 'conflicting_scoped_documents'
```

The six fixed disposition rows remain `readme_notice_unresolved`; supported
main-ID agreement remains **107/173** and LICENSE-3B remains Open. There was
no exact-reference production change, no six-key rerun and no repeat of the
202-config collection. A future role-bearing document/notice contract would
need its own reviewed applicability and negative controls before these rows
could be promoted. This is an existing LICENSE-3B scope limit, not a new gate.
