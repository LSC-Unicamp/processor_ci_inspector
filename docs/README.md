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
- Other `src/` modules handle inputs, static discovery, simulation and later
  discovery consumers. Their algorithms are unaffected by this layout change.
- `scripts/` holds maintenance and reproduction commands. `tests/` holds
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

Former flat paths such as `src.observation_contract` and
`src.fst_observation_reader` resolve to the same module objects for existing
callers and tests. New code should import from `src.observation`.
