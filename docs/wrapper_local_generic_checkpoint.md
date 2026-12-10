# HDL-3C wrapper-local generic consumer checkpoint

On 2026-12-10 the Inspector neutral GHDL/NVC Makefile route consumed the
`core-config/v1` 1.2.0 `integration.wrapper.vhdl_generics` projection separately
from core-direct `design.vhdl_generics`. The shared contract revision was
`bc0f3a5`; both system Python and
`/tmp/processorci-inspector-cocotb-2.1/bin/python` imported it from
`/home/gabcro/Code/Processor_CI/processor_ci_configuration_contracts/src`.

For a nonempty wrapper-local selection, the route reads the selected wrapper
bytes, checks that its `processorci_top` entity has one generic clause and
each selected name has one case-insensitive declaration of the matching VHDL
`boolean` or `integer` type, then emits typed `-gNAME=value` tokens in selection
order. It rejects missing, duplicate and mismatched declarations before
creating a Makefile. The original core-direct forwarding check runs separately.
The Makefile records `PROCESSOR_CI_WRAPPER_SHA256` in a comment and appends the
selections to Cocotb `SIM_ARGS`, which GHDL passes to `-r` and NVC passes to
`-e`. The selected frontend executable, source order, libraries and flags use
the existing route. Jobs without wrapper-local selection generate the same
Makefile bytes as before. The captured SHA is a build-plan artifact hash; the
current route does not recheck the file at simulation time or project the hash
into the normal CLI labels report. The CLI owner must consume that evidence.

Focused command:

```sh
PATH=/tmp/processorci-inspector-cocotb-2.1/bin:$PATH \
  /tmp/processorci-inspector-cocotb-2.1/bin/python -m pytest -q \
  tests/test_neutral_wrapper_generics.py tests/test_neutral_nvc_observation.py \
  -k 'not native_nvc_fixture'
```

Result: **18 passed, 1 deselected**. The selected synthetic GHDL 6.0.0 and
NVC 1.23.1/Cocotb 2.1.0 builds ran once each. Captured frontend argv included
`-gENABLE=true`; a wrapper assertion requiring `ENABLE` passed at runtime.
Focused tests also cover boolean true/false, integers, missing/wrong/changed
artifact declarations, case-insensitive duplicates, the core-direct guard,
and v1.1/v1.2 no-selection byte equality.

The checked `/home/gabcro/Code/Processor_CI/wrappers/F03x.vhd` bytes hash to
`a7c6dec66126748d8a3a04d40edb3768ff78ac998d38037cd25f9f298a71a575`.
The consumer validates its `PIPELINED_WISHBONE` boolean and produces
`-gPIPELINED_WISHBONE=true`. This is a pinned artifact check, not a normal F03x
Inspector run. The normal CLI cannot yet accept the approved `wrapper` field:
`src/main.py` still computes `unsupported_integration = integration.keys() -
{'bindings'}`. The main.py owner must update that preflight after LICENSE-3A
settles, then run the pinned F03x normal CLI and carry the Makefile hash and
effective arguments into labels evidence.

HDL-3C remains open for the normal pinned CLI result, general checked Wrapper
binding and CFG-02 equality, authored NVC flag equality, architectural
retirement, and supported characterization. The existing GHDL and NVC
real-core diagnostic observations and F03x CSV comparison remain separate
evidence; this consumer checkpoint does not claim them as a normal pass.
