# Inspector scripts

The maintained commands remain at their existing paths:

| Command | Purpose |
| --- | --- |
| `inspect_static.py` | Save scoped static HDL and License findings |
| `compare_reference_csv.py` | Compare saved results with reviewed references |
| `validate_golden_cases.py` | Check selected known-core output cases |
| `run_cores_from_file.py` | Drive a selected batch from an input list |

Milestone-specific programs live under `reproduce/license/`,
`reproduce/hdl/` and `reproduce/forwarding/`. The old top-level names remain
executable/importable wrappers so recorded commands and focused tests keep
working. Their checkpoint documents retain the arguments and tool revisions
used for the original run.
