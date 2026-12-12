# Inspector documentation

| Guide | Use it for |
| --- | --- |
| [How Inspector works](how-it-works.md) | Input, analysis, simulation and result boundaries |
| [Commands](commands.md) | Current CLI routes and maintained commands |
| [Configuration and reports](configuration-and-reports.md) | Neutral/legacy input, partial reports and reference comparison |
| [Observation backend](observation.md) | M2 source map, phase rules, formats and limits |
| [Forwarding workflow](forwarding_detection_workflow.md) | Existing forwarding probes and audit process |

The [frozen ledger](active-m1-m2-freeze-ledger.md), [checklist](project-progress-checklist.md)
and [M2 acceptance decision](m2_obs_bounded_backend_acceptance.md) record
reviewed status. The [evidence index](evidence/README.md) points to saved
checkpoints. Evidence describes its tested revision and may retain older
source paths; the guides above describe the current layout.

## Repository layout

- `src/main.py` and `src/cocotb_labeler.py` remain the CLI and Cocotb entry
  points. `src/observation/` contains the bounded live/waveform backend.
- `src/input/` handles neutral/legacy inputs and static workflow projection.
  `src/static/hdl/` and `src/static/license/` hold source-only analysis.
  `src/discovery/` holds the existing Branch, Datapath, Forwarding and
  pipeline observation modules. Their algorithms are unaffected by this move.
- `scripts/` keeps one implementation per command at its existing path;
  the [script map](../scripts/README.md) groups them by purpose. `tests/` holds
  focused checks and pinned fixtures. `golden_cases/` and `references/` hold
  different kinds of expected results.
- Generated build output, traces and reports are run artifacts unless
  deliberately committed as pinned fixtures.

## Source map

| Task | Current module |
| --- | --- |
| Exact-phase result selection | `src.observation.contract` |
| Reviewed binding admission and pinned SV associations | `src.observation.binding_admission`, `sv_source_binding` |
| Live Cocotb, FST and GHW readers | `src.observation.live_reader`, `fst_reader`, `ghw_reader` |
| Capture composition and routing | `src.observation.provider`, `backend_policy` |
| Attributed value comparison | `src.observation.parity` |
| Resolve the input and preserve static findings | `src.input.neutral_input`, `src.input.neutral_workflow` |
| Identify original HDL and License evidence | `src.static.hdl.discovery`, `src.static.license.discovery` |
| Run existing dynamic discovery consumers | `src.discovery.datapath`, `src.discovery.forwarding`, `src.discovery.branch` |

Former flat paths such as `src.observation_contract`,
`src.neutral_workflow`, `src.license_discovery` and `src.Datapath` resolve
to the same module objects for existing callers and tests. New code should
import from the feature packages. `src/_legacy_aliases.py` resolves former
package and source-root bare imports without flat alias files. Package imports
register that resolver in `src/__init__.py`; `src/sitecustomize.py` covers
`PYTHONPATH=src`, and the CLI and Cocotb entry points register it when run
directly. Their command paths remain unchanged.
