# Inspector scripts

Each command has one implementation at its existing `scripts/` path. Run it
from the repository root or pass its absolute path. The files below are grouped
by purpose here rather than copied into another tree.

| Command | Purpose |
| --- | --- |
| `inspect_static.py` | Save scoped static HDL and License findings |
| `compare_reference_csv.py` | Compare saved results with reviewed references |
| `validate_golden_cases.py` | Check selected known-core output cases |
| `run_cores_from_file.py` | Drive a selected batch from an input list |
| `compare_static_audit.py` | Compare static License and source-set HDL dialect with the reviewed 202-key audit CSVs |

| Evidence area | Commands |
| --- | --- |
| License | `audit_gnu_election.py`, `audit_gnu_tracked_notices.py`, `compare_license_only.py`, `verify_license3b_source_identity.py` |
| HDL | `compare_hdl_pinned.py` |
| Forwarding | `audit_forwarding_results.py`, `validate_forwarding_regressions.py`, `rerun_forwarding_revision8.py` through `rerun_forwarding_revision11.py` |

The corresponding [evidence index](../docs/evidence/README.md) retains the
arguments and tool revisions used for the original runs.
