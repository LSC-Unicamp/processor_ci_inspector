# Neutral CLI wrapper-generic preflight

Date: 2026-12-10. Scope: the smallest correction that lets a
core-config/v1 1.2.0 `integration.wrapper.vhdl_generics` selection pass the
Inspector neutral CLI preflight and reach `create_neutral_cocotb_makefile`
from resolved inputs.

## Change

`src/main.py` (`_run_neutral_core`) previously allowed only
`integration.bindings` through its unsupported-integration preflight and
rejected every other key, including the schema-validated 1.2.0 `wrapper`
key. The allow set is now `{"bindings", "wrapper"}`; the error message and
all other preflight behavior are unchanged. This is the only production
edit; the shared contract package, `src/cocotb_makefile_creator.py`, and
the frozen diagnostics are untouched.

Boundary behavior after the change:

- **v1.2.0 `integration.wrapper`** passes preflight. The v1.2 schema owns
  the typing (`vhdl_generics` values are boolean or integer, property names
  are VHDL identifiers); the contract resolver rejects wrapper selections
  that collide case-insensitively with each other or with core generic
  names (`conflicting_generic` at `$.integration.wrapper.vhdl_generics`).
- **v1.0/v1.1 wrapper selections** still fail at `load_core`: both older
  schemas set `additionalProperties: false` on `integration` and do not
  define `wrapper`, so `read_neutral_core` raises `ContractError` with code
  `schema` before any Inspector preflight runs. No Inspector code emulates
  that rejection.
- **Unknown integration keys** (for example the schema-valid 1.2.0
  `clocks`/`reset`/`bus_interfaces`/`memory` keys, or any key absent from
  the allow set) are still rejected by the Inspector preflight with
  `unsupported Inspector integration fields: <sorted keys>` during the
  `build_plan` phase; static labels and the failure reason are preserved in
  the report.
- **Nonempty `integration.bindings`** still passes the Inspector preflight
  and is rejected later at Makefile planning
  (`neutral Inspector wrappers do not support integration bindings`),
  before any Makefile is written.
- **Core-direct `design.vhdl_generics`** forwarding is unchanged: a selected
  core generic that the wrapper does not declare and forward verbatim still
  fails the guard `wrapper ... does not directly forward selected VHDL
  generic ... to ...` at `build_plan`.
- **Verilator** still rejects wrapper VHDL generics (`neutral Inspector
  wrapper VHDL generics require a VHDL frontend`).
- **No default inference**: only the explicitly selected generics enter the
  build. The Makefile consumer requires exactly one matching typed
  declaration per selection in the `processorci_top` entity (boolean
  selection → `boolean` declaration, integer selection → `integer`); a
  declared-but-unselected generic produces no `-g` argument, and an
  entity default (`:= false`/`:= 0`) is never treated as a selection.

## Evidence locations

For a successful neutral run with wrapper selections, the selected frontend
receives one `-g<NAME>=<value>` argument per selection
(`-gENABLE=true` for a boolean `true`, `-gCOUNT=7` for an integer `7`).
Two evidence carriers exist:

1. **Generated Makefile.** `create_neutral_cocotb_makefile` writes
   `# PROCESSOR_CI_WRAPPER_SHA256 <sha256>` immediately after the header
   comment, where the digest is the SHA-256 of the selected wrapper file's
   exact bytes, and records the arguments in
   `override SIM_ARGS += -g<NAME>=<value> ...` (VHDL frontends only).
2. **Report labels.** `labels[<core>]["simulation"]["frontend_invocations"]`
   records the actual frontend argv (through the capturing launcher) on
   success, and `_mark_analysis_failed` records whatever argv was observed
   up to the failure, so the `-g` arguments appear in the normal CLI report
   once the simulation phase has started the frontend.

## Report limit (exact)

The CLI report has **no stable field for the wrapper SHA**. The label schema
(`inspection_input`, `hdl_evidence`, `simulation`, static keys, `forwarding`)
projects the effective job digest and the observed frontend argv, but not
the wrapper file digest; the SHA is computed inside Makefile planning and
exists only in the generated Makefile. In a normal CLI run that Makefile is
written to `workdir/Makefile` inside the per-core `TemporaryDirectory`
created by `core_labeler` and is deleted when the run ends, so the SHA is
transient for normal runs. It remains durable whenever the Makefile is
retained (for example explicit `makefile_path` callers or a retained
workdir), and the actual `-g` argv remains durable in
`frontend_invocations`. Closing this limit would require a label-schema
change; per the checkpoint decision, this worker makes no broad
label-schema edits.

## Coverage

`tests/test_neutral_wrapper_generic_cli.py` drives `_run_neutral_core` in
process with a fake `ghdl` frontend and a monkeypatched `make` (no real core
build) and covers:

1. a valid 1.2.0 wrapper boolean reaching Makefile planning, capturing
   `-gENABLE=true` and the wrapper SHA in the Makefile, with the actual argv
   in `frontend_invocations`, and no `-g` argument for the declared but
   unselected `COUNT`;
2. a v1.1.0 wrapper selection rejected by the contract (`ContractError`,
   code `schema`);
3. an unknown (schema-valid `clocks`) integration key rejected by the
   Inspector preflight with static labels surviving the failure;
4. nonempty `integration.bindings` still rejected at Makefile planning;
5. the core-direct `design.vhdl_generics` forwarding guard remaining in
   force.

The pinned opt-in F03x diagnostic (`tests/test_f03x_neutral_cli.py`,
`RUN_F03X_NEUTRAL_CLI=1`) is unaffected: its document is 1.1.0 without an
`integration` key and exercises the core-direct catalog route, which still
fails at `build_plan` with the forwarding-guard error.
