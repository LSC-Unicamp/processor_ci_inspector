# M2-OBS Verilator live-adapter rerun with date-stable trace proof

The earlier opt-in test passed its Cocotb case but failed an exact raw FST
hash check. The source-only saved-trace review established that the two
converted traces differed only in the leading `$date` block. The test now
records each run's raw FST and converted VCD hashes, requires the reviewed
1,077-byte VCD body to match after removing exactly that complete date block,
and passes the actual raw hashes to the bounded reader. Any other declaration,
event, time or formatting difference still fails the canonical hash check.

On 2026-12-12, `M2_VERILATOR_ADAPTER=1 python -m pytest -q
tests/test_m2_verilator_live_adapter.py` passed **1/1** in 10.54 seconds. Its
one Verilator compile and one Cocotb run passed XML 1/1 and produced two
ReadOnly live rows plus six matching settled reader rows. The new 679-byte
FST SHA-256 was
`d99c37e5beea16ac99badabf0480fd846cd42be4f4dc6db01fe10428181db140`;
the 1,077-byte converted VCD SHA-256 was
`7d23a95cd6aa025c02460ef2e6a6d012c0057d7031bc634762af8d522628375d`.
After removing the leading date, its digest was the accepted
`63deda200c5e81a79e1676d475b33b95430184c38dd3a3ace0d4eaddd4dbce12`.
The local run report is
`/tmp/pytest-of-gabcro/pytest-53/test_pinned_verilator_live_ada0/checkpoint.json`.

This resolves that opt-in test's date-dependent false failure for the pinned
fixture. The waveform reader still supplies settled-at-timestamp evidence;
it does not prove waveform ReadOnly/delta equivalence. General bindings,
aliases, unknown FST values, module consumers and the default format remain
open under the existing `M2-OBS` gate.
