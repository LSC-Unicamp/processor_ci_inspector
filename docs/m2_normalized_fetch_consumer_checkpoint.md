# M2-OBS normalized fetch consumer checkpoint

`M2-OBS` remains Open. Datapath's `_record_signature_fetch` now accepts an optional `normalized_result` and `verified_binding` pair. Omitted inputs retain the legacy raw-address path. A supplied pair is checked before either raw address handle is accessed; an invalid pair records no fetch event. A valid pair still passes through the existing handshake, canonical-PC, deduplication, and prior-PC backfill logic.

The boundary accepts exact `Result` and `Binding` objects with a caller-asserted `source_verified=True`, matching logical path and source digest, scalar index, 32-bit width, and a result observed at the binding's live path. The result must select a visible live source in `ReadOnly` at a nonnegative integral picosecond time, with 32 binary bits and a fully known mask. This consumer does not establish binding provenance from equal values.

The pinned PicoRV32 public `read_batch` excerpt is `tests/fixtures/m2_picorv32_public_read_batch_retry_excerpt.json` (SHA-256 `c18abacd2dc5e5736c05f39ff33c99c70cd4b30158b0371dd0c6f4e01db77d90`). Its verified source digest is `0836050971b3c6cdd28ac3b1e5719a67fb645161912bef1e472e63995ceb0622`; the logical path is `Processor.mem_addr` and live path is `processorci_top.Processor.mem_addr`. The two public rows validate as address inputs: 0 at 34,002 ps and 4 at 52,005 ps. Their 0/4 program is not the cycle-signature program, so these rows are not counted as signature fetches or architectural signature evidence.

Pure tests use separate synthetic `ReadOnly` evidence at a cycle-signature PC to exercise the event path. Rejection cases cover source, path, index, width, time, phase, source verification, unknown bits, partial mask, visibility, selection, pair completeness, and raw-handle fallback. Three existing legacy fetch controls were rerun. No simulator, converter, or full signature run was used.

General generated-wrapper binding, waveform `ReadOnly`/delta and alias semantics, full consumer adoption, and format choice remain open. The next supervisor slice can decide whether one real opt-in consumer run is justified by exact source and handshake evidence.

Supervisor review made the optional path return unavailable when neither
package nor scratch `observation_contract` import exists, then added a pure
missing-module control. The focused new and three existing legacy fetch tests
passed on review: `32 passed, 142 deselected`. No simulator was run.
