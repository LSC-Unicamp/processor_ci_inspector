# LICENSE-3B survey and evaluation source identity

The independent `license_audit.csv` cites a release-survey tree, while the
one-time LICENSE-3B evaluation used the current RV-Bench tree. This read-only
check compares the inputs relevant to those references before interpreting
differences between the reference and the new detector.

```sh
python scripts/verify_license3b_source_identity.py \
  --survey /run/media/gabcro/cum_starved_beast/RV-Bench-v1-release/rvbench-v1.3 \
  --current /home/gabcro/Code/Processor_CI/RV-Bench \
  --audit /home/gabcro/Code/Processor_CI/license_audit.csv
```

The script reads the 202 audit rows and checks three exact identities:

| Input | Result |
| --- | ---: |
| Survey and current `config/cores/*.json` bytes | 202/202 SHA-256 matches |
| Survey and current distinct source checkout HEADs | 176/176 matches |
| Files cited by the 173 `supported` audit rows | 191/191 SHA-256 matches |

The audit CSV SHA-256 is
`c502f09cf14834213fdb0f85f8c5fd28dc4d8abcca442f0b8a0b82d63ea096a6`.
The source-file comparison maps each absolute survey `evidence_path` under
`work/_surveys/v1.3.1-checked-container/cores/<folder>` to the same relative
file under current `cores/<folder>`. It checks every semicolon-separated cited
file, including configurations that share one source checkout. All checked
files existed in both trees; none differed.

This removes source-byte and configuration-byte drift as explanations for the
reviewed audit rows. It does not validate the audit's license interpretation,
prove unchanged files beyond the cited evidence, or turn the 173 rows into a
ground-truth accuracy denominator. The 128 differing `supported` rows still
need the case-level disposition described in
[the LICENSE-3B comparison](license3b_comparison.md).
