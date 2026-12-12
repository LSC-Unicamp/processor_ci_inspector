# Bounded observation backend

The accepted M2 backend is implemented in `src/observation/`. New imports use
`src.observation.contract`, `binding_admission`, `live_reader`, `fst_reader`,
`ghw_reader`, `provider` and `backend_policy`. Former flat `src.*` module
paths still import the same objects. This move changes layout, not evidence
rules.

A caller requests one logical path, source digest, index, width, physical
picosecond time and sampling phase. It supplies a separately reviewed
`Binding(source_verified=True)`; equal values or names cannot establish
that assertion. Selection retains observed path, source, bits, known mask,
visibility and rejection reasons.

For supported `settled-at-timestamp` requests, the public policy selects
Verilator FST, GHDL GHW or NVC FST for pinned profiles. For `ReadOnly`, it
uses independently phase-verified live Cocotb evidence. A saved waveform
cannot claim that phase. Missing paths, unproved time units, ambiguous element
IDs, unknown formats and unsupported phases yield a proven same-phase live
fallback or an explicit unresolved result. Unknown bits remain unknown in
the known mask.

The [M2 acceptance matrix](m2_obs_bounded_backend_acceptance.md) names exact
fixtures and limits. It does not establish general source binding, waveform
delta or alias identity, a universal format default, or GPR/Datapath/ISA
correctness. Later consumers must validate each new binding and retain phase
and provenance.
