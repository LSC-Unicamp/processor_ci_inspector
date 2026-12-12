# Frozen LICENSE-0/1B candidate audit: `licenseid==0.4.3`

Bounded evaluation on 2026-12-10 from accepted `b471530`. This is evidence for
the dependency decision in §4.1, not a production change or LICENSE-0/1B
acceptance. The sole external candidate was `licenseid==0.4.3`; the existing
fixtures and four pinned hardware documents formed the complete matrix.

## Isolated setup and cost

The package was installed only in `/tmp/licenseid_043_audit_31582638837f`.
Its wheel is 126,388 bytes, SHA-256
`5824d82e2601181ed8f8b0a1622228b2c323b11ecb5a2f42d224f318e909a133`.
It installed 12 dependencies: beautifulsoup4 4.15.0, certifi 2026.11.20,
charset-normalizer 3.5.3, click 8.5.1, idna 3.21, py-spdx-license 0.0.1,
RapidFuzz 3.14.7, requests 2.34.2, rfc8785 0.1.4, soupsieve 4.1.4,
typing_extensions 4.16.0 and urllib3 2.8.0. The venv occupies 32 MiB.

One database update used pinned SPDX License List **3.27.0**, released
2025-07-01. It fetched the SPDX release tarball, SPDX metadata, and GitHub
popularity CSV, then stored 699 licenses, 79 exceptions and 13,297
fingerprints for 667 licenses. The 47,806,942-byte tarball SHA-256 is
`7a1eade71449d2ff3ae42957452f6e3a660a3704b477d0e72afc2b43be94c907`;
the 23,674,880-byte SQLite database SHA-256 is
`09812a1c767428f469c97336d9ef29b8e3c845b4af983ed5473eff5ad2618071`.
The fetched `licenses.json` and `popularity.csv` SHA-256 values are
`441e86b40b714925d21569627ae5e076bd2da0b39d7b923e06cf891cd137b12c`
and `81856b3090b47ca8c3951ca5dcb7abe3443c85f0c1e6ce265ab891ed404e056f`.
The database directory, including cache and wheel copy, occupies 70 MiB.
One build took 12.75 s wall time and 158,724 KiB peak RSS. The 17-case
runtime took 4.72 s wall time and 53,496 KiB peak RSS in one process; case
times ranged from 0.6 to 606 ms. These are single-run local measurements.

Runtime used the explicit local SQLite path. A separate match with
`socket.socket` replaced by an exception still returned `MIT`, demonstrating
that this read path did not require network. The package's updater requires
network for setup; no runtime update was invoked.

## Fixed fixture matrix

The table reports the top default Python `AggregatedLicenseMatcher.match(text=...)`
result. `--exact`/`exact=True` filtering retains only results whose `exact`
metadata is true. Scores are ranking scores, not a proof that every clause is
unchanged; the package can report score 1.0 with similarity below 1.0.

| Input and required outcome | Default top: ID, method, score / similarity | Exact result | Finding |
| --- | --- | --- | --- |
| Existing MIT fixture → MIT | MIT, text, 1.0000 / 0.9769 | none | Strict misses a positive copyright variation. |
| Existing Apache fixture → Apache-2.0 | Apache-2.0, text, 1.0000 / 1.0000 | Apache-2.0 | Positive. |
| Existing BSD fixture → BSD-2-Clause | BSD-2-Clause, text, 1.0000 / 0.9853 | none | Strict misses a positive. |
| Pinned VexRiscv `LICENSE` → MIT | MIT, text, 1.0000 / 0.9769 | none | Default retains selection; strict breaks it. |
| Pinned CV32E40X `LICENSE` → SHL-0.51 | SHL-0.51, text, 0.9969 / 0.9469 | none | Default retains selection; strict breaks it. |
| Croc `LICENSE.md` → SHL-0.51 | SHL-0.51, text, 0.9958 / 0.9458 | none | Default handles Markdown; strict misses. |
| airisc SHL-2.1 notice → declared Apache-2.0 WITH SHL-2.1 | Apache-2.0 WITH SHL-2.1, tag, 1.0000 / n.a. | same | Declaration recognized; this does not verify the short notice as full license text. |
| `SPDX-License-Identifier: MIT OR Apache-2.0` → expression | Apache-2.0 OR MIT, tag, 1.0000 / n.a. | same | Valid expression canonicalized. |
| `Apache-2.0 WITH SHL-2.1` → expression | Apache-2.0 WITH SHL-2.1, id, 1.0000 / n.a. | same | Bare WITH expression recognized. |
| Unrelated hardware prose → no ID | LPPL-1.3a, text, 0.5909 / 0.5909 | none | Default false positive without threshold. |
| MIT plus appended military-use prohibition → no standard ID | MIT, text, 1.0000 / 0.9508 | none | Default false positive. |
| MIT prohibition inserted before warranty → no standard ID | MIT, text, 1.0000 / 0.9508 | none | Default false positive. |
| MIT copyright owner line with `military use is prohibited` → no standard ID | MIT, text, 1.0000 / 0.9643 | none | Default false positive inside the copyright line. |
| MIT extra `Copyright 2026 Example. No commercial use.` line → no standard ID | MIT, text, 1.0000 / 0.9655 | none | Default false positive inside copyright area. |
| MIT `without restriction` changed to `subject to no military use` → no standard ID | MIT, text, 1.0000 / 0.9544 | none | Default false positive in operative clause. |
| CV32E40X SHL-0.51 plus appended military-use prohibition → no standard ID | SHL-0.51, text, 0.9978 / 0.9478 | none | Default false positive. |
| CV32E40X SHL-0.51 first `without limitation` changed to `subject to no military use` → no standard ID | SHL-0.51, text, 0.9954 / 0.9454 | none | Default false positive in operative clause. |

The fixed matrix has six full-text positives, two explicit expressions, one
declared notice, seven semantic negatives and one unrelated control. Default
ranking identifies all six full-text positives and the notice, but also gives
the intended standard ID to all seven semantic negatives. Exact filtering
rejects all seven semantic negatives but retains only one of six full-text
positives. A bare `MIT OR Apache-2.0` string, without a declaration marker,
was not parsed as an expression: the Python API ranked `ECL-2.0` as a fuzzy
text result at 0.7647, while the CLI's default threshold reported no license.
The explicit tagged expression above is the appropriate declaration probe.

The hardware files matched the prior comparison's SHA-256 pins: VexRiscv
`230178ba3f6cb6cf94ec301a9208fa6870e62c1ed83f20543f059622c3619760`,
CV32E40X `6527a46225891b976fa94f634f6ee0cd22e1c7129d6f11c5c98c997627625fc7`,
Croc `b8c7c1f303fd357d83b6572a0b03157e4e4ab20dade3628146baaeffaed7519e`,
and airisc `408717f928b9f9024ef7154b057ff9907d5343a15bd1432659974fa67f7dcc95`.

## Reproduction and decision

Commands executed (the probe script was temporary and made no repository edits):

```sh
python -m venv /tmp/licenseid_043_audit_31582638837f
/tmp/licenseid_043_audit_31582638837f/bin/python -m pip install --disable-pip-version-check 'licenseid==0.4.3'
mkdir -p /tmp/licenseid_043_db_31582638837f
/usr/bin/time -f 'build_wall_s=%e build_peak_kb=%M' timeout 120s /tmp/licenseid_043_audit_31582638837f/bin/licenseid --db /tmp/licenseid_043_db_31582638837f/licenses.sqlite update --version 3.27.0
/usr/bin/time -f 'runtime_wall_s=%e runtime_peak_kb=%M' env -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY /tmp/licenseid_043_audit_31582638837f/bin/python /tmp/licenseid_043_probe_31582638837f.py
/tmp/licenseid_043_audit_31582638837f/bin/licenseid --db /tmp/licenseid_043_db_31582638837f/licenses.sqlite match --text 'SPDX-License-Identifier: MIT OR Apache-2.0' --json --exact --top 2
```

The probe loaded the three existing text constants from
`tests/test_license_text_adapter.py` with `ast.literal_eval`, read the four
pinned files, and applied the seven fixed semantic mutations shown above.
The temporary script path is an audit aid, not a new mandatory gate.

**Decision:** `licenseid==0.4.3` leaves the frozen LICENSE-0/1B blocker open.
Its default matching permits the two original well-formed copyright-line
restrictions and additional in-clause restrictions. Its exact mode blocks them
but loses required pinned MIT and SHL-0.51 selections and a BSD fixture.
The package and local SPDX database may be useful recognition evidence, but
this bounded result does not establish a safe complete-clause verifier or
justify a production switch.
