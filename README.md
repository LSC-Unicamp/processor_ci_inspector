# ProcessorCI Inspector

ProcessorCI Inspector analyzes processor repositories and produces metadata used by
the ProcessorCI suite. It focuses on repository-level and RTL-level facts such as
license, HDL language, datapath style, cycle behavior, and register-file labels.

This repository is the inspection component of ProcessorCI. It is commonly used
before wrapping, testing, or benchmarking a core because its outputs help the
rest of the flow understand what kind of processor is being handled.

## Repository Layout

```text
src/              Stable CLI entry points and feature packages
  input/          Neutral and legacy input resolution
  static/         HDL and License source analysis
  observation/    Bounded live and waveform backend
  discovery/      Branch, Datapath, Forwarding and pipeline discovery
tests/            Unit tests for classifiers and register-file discovery
golden_cases/     Expected label outputs for known processors
scripts/          Maintained commands and reproduction wrappers
references/       Reviewed configuration expectations for report comparison
docs/             Current guides and frozen status
  evidence/       Pinned milestone records grouped by area
requirements.txt  Python dependencies
```

The original flat module imports and script command paths remain available for
existing callers. See the [documentation map](docs/README.md) and
[script map](scripts/README.md) for the current locations.

## Installation

```bash
git clone https://github.com/LSC-Unicamp/processor_ci_inspector.git
cd processor_ci_inspector
python3 -m venv env
. env/bin/activate
pip install -r requirements.txt
```

The neutral configuration route also uses the shared ProcessorCI contract
package. In a source workspace with both repositories, install it with
`pip install -e /path/to/processor_ci_configuration_contracts`. Legacy flat
input remains on its existing route during the staged migration.

Activate the virtual environment before running the tool in a new shell:

```bash
. env/bin/activate
```

## Inputs

Inspector expects ProcessorCI-style configuration and wrapper inputs:

- A processor checkout or a directory containing processor checkouts.
- A configuration directory with JSON files that describe source files, include
  directories, top modules, language version, and repository metadata.
- A wrapper directory with ProcessorCI-compatible wrapper files.
- The ProcessorCI controller/bus adapter internals when simulation-based
  inspection is needed.

A typical configuration entry looks like:

```json
{
  "darkriscv": {
    "name": "darkriscv",
    "folder": "darkriscv",
    "sim_files": [],
    "files": ["rtl/darkriscv.v"],
    "include_dirs": ["rtl"],
    "repository": "https://github.com/darklife/darkriscv",
    "top_module": "darkriscv",
    "extra_flags": [],
    "language_version": "2005"
  }
}
```

## Quick Start

Run a prepared checkout with a neutral `core-config/v1` document and an
existing ProcessorCI wrapper.

```bash
python src/main.py --input-format neutral --frontend verilator -s ibex \
  -d /path/to/prepared-checkouts -c /path/to/ibex.json \
  -t /path/to/wrappers -o /path/to/output
```

Inspector reads the checkout from the config's `folder` relative to `-d` and
records its Git revision. For a prepared archive, pass its revision with
`--source-revision`. Use `--catalog` if a configuration contains catalog
selections. For neutral batch mode, use `-b` with a configuration directory
and select a frontend compatible with the batch.

Neutral reports include `main_hdl`, `main_license`, and their evidence even
when a later build or simulation fails. The report records the selected
frontend and its observed argument vectors. Use `ghdl` for supported native
VHDL work-library jobs. See the [neutral input checkpoint](docs/evidence/input/neutral_input_checkpoint.md)
for the supported wrapper and build inputs.

For existing flat configurations, run the compatibility path.

```bash
python src/main.py --input-format legacy \
  -s darkriscv \
  -d /path/to/processors \
  -c /path/to/configs \
  -o /path/to/output \
  -t /path/to/wrappers
```

Run batch inspection over a directory of processors:

```bash
python src/main.py \
  -b \
  -d /path/to/processors \
  -c /path/to/configs \
  -o /path/to/output \
  -t /path/to/wrappers
```

## Outputs

Inspection results are written as JSON files in the selected output directory.
Depending on the available inputs, results may include:

- Detected license.
- Main HDL language.
- Word size.
- Datapath/cycle classification.
- Register-file labels or related metadata.

Golden outputs used for regression checks live in `golden_cases/`.

## Development

Run the unit tests with:

```bash
pytest
```

Validate golden cases with:

```bash
python scripts/validate_golden_cases.py
```

Compare saved reports with the 202 configuration references:

```bash
python scripts/compare_reference_csv.py \
  --reports-dir /path/to/inspector-results \
  --json-report /path/to/comparison.json
```

The comparison reads reports without rerunning Inspector. It reports matches,
missing results and disagreements separately. See
[the reference evaluation guide](docs/reference_csv_evaluation.md) before
adding an expected value for a new module. Simulator-based inspection uses
Cocotb 2.1.0 from `requirements.txt`.

The [documentation index](docs/README.md) maps current commands and source
modules. The accepted M2 observation backend now lives in `src/observation/`;
existing flat `src.*` observation imports remain compatible.

The first neutral static detector can save direct-RTL HDL and scoped License
results for that comparison without starting a simulator. See the
[HDL checkpoint](docs/evidence/hdl/hdl_discovery_checkpoint.md) and
[License checkpoint](docs/evidence/license/license_discovery_checkpoint.md) for its command,
evidence and current limits.

Keep generated files out of commits when possible, especially `__pycache__/`,
virtual environments, simulation output, and temporary inspection artifacts.
See [docs/README.md](docs/README.md) for maintenance notes.

## Contributing

Issues and pull requests are welcome. Keep changes focused, include tests for
new classifiers or discovery behavior, and document any new output fields.

## License

This project is licensed under the [MIT License](LICENSE).
