# How Inspector works

Inspector reads a selected processor source revision and configuration,
collects static License and original-HDL evidence, and optionally runs a
prepared wrapper in a selected simulator. Static findings survive later
preparation, build or simulation failure as partial results. It records the
effective frontend arguments separately from the requested configuration.

The neutral `core-config/v1` route resolves the effective job before building
it. The no-flag command still uses the legacy compatibility route. Inspector
consumes a prepared wrapper and reports missing or unobservable connections;
it does not repair a wrapper while characterizing a core.

Cocotb drives reset, clock, memory and workloads. The [observation backend](observation.md)
returns source-bound values with physical time, phase and known-mask evidence
for its pinned profiles. A matching signal name, value or signature does not
prove a binding, core or wrapper correct. Unsupported evidence produces an
unresolved or partial result.

The [frozen ledger](active-m1-m2-freeze-ledger.md) is the current gate status.
Historical checkpoints remain tied to their saved revisions. M2 is accepted
under the [bounded criterion](m2_obs_bounded_backend_acceptance.md); this
acceptance does not implement later GPR, Datapath, Forwarding or ISA phases.
