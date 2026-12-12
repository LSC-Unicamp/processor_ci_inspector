# Commands

The existing Inspector entry point remains `src/main.py`. From the repository
root, with project dependencies installed:

```bash
python src/main.py --input-format neutral --frontend verilator -s ibex \
  -d /path/to/prepared-checkouts -c /path/to/ibex.json \
  -t /path/to/wrappers -o /path/to/output
```

Neutral input requires `--frontend` (`verilator`, `ghdl` or `nvc`). A prepared
single-core archive may supply `--source-revision`; selected catalog values
may require `--catalog`. Use `-b` instead of `-s` for batch mode.

```bash
python src/main.py --input-format legacy -s darkriscv \
  -d /path/to/processors -c /path/to/configs \
  -t /path/to/wrappers -o /path/to/output
```

Omitting `--input-format` currently selects the same legacy route. This
compatibility default is unchanged. Use `python src/main.py --help` for the
complete flags and timeout controls.

Maintained read-only evaluation commands also retain their paths:

```bash
python scripts/inspect_static.py --help
python scripts/compare_reference_csv.py --help
python scripts/validate_golden_cases.py --help
```

The comparison reads saved reports without rerunning simulation. The
[evidence index](evidence/README.md) points to milestone-specific commands.
