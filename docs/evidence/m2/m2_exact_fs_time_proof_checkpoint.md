# M2-OBS exact femtosecond time proof checkpoint

This source-only increment adds `Candidate.time_unit_fs_proofs` as the final optional field. A waveform candidate must carry exactly one positive plain-integer unit in either the existing picosecond tuple or the new femtosecond tuple. Selection compares integer products: `ticks * unit_ps == request.time_ps` or `ticks * unit_fs == request.time_ps * 1000`. It requires a plain nonnegative integer tick and rejects missing, conflicting, malformed, off-grid, or relabeled time evidence. Existing path, source, index, ID, width, bit-mask, and phase checks remain in place. The ps reader candidates still use `(1,)` with an empty fs tuple.

The committed `tests/fixtures/m2_parity_nvc_live.vcd` is 877 bytes with SHA-256 `a9b48640aa7ade225f5132f5cc0e730957cd94d13032976f53b9f58ef6cbfd7b`. The test asserts its sole `1fs` timescale and raw checkpoints `#5000000` and `#15000000`, and checks selected values and sentinel `U` from that file. The accompanying committed 498-byte FST has SHA-256 `7f224614b67459ef52e18b42320362bb01c387c0a29e13cfaeb0010ceaa9f1ca`. Fixture-specific source and wrapper pins are `34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0` and `f6e9da8e0522937d504606e5273360d8b85b9ba11d5c7e6fee5608533fb15284`. Synthetic waveform candidates use the fixture-specific provenance binding and pass at 5,000 and 15,000 ps; a `ReadOnly` request still rejects them with `phase_mismatch`. This proves contract arithmetic, not NVC decoding, waveform phase, aliases, or general binding.

Verification commands:

```text
sha256sum tests/fixtures/m2_parity_nvc_live.vcd
rg -n '\$timescale|1fs|^#(5000000|15000000)$' tests/fixtures/m2_parity_nvc_live.vcd
python -m pytest -q tests/test_m2_exact_fs_time_proof.py tests/test_observation_contract.py tests/test_observation_provider.py
python -m py_compile src/observation_contract.py tests/test_m2_exact_fs_time_proof.py
git diff --check
```

The focused pytest run passed: 85 tests in 0.58 seconds. Syntax and diff checks passed. `dataclasses.asdict(Candidate)` now includes `time_unit_fs_proofs`, defaulting to `()`; callers that JSON-serialize that dictionary will see an additional empty array. No external schema or product label was changed.

M2-OBS remains Open for NVC reader integration, alias and phase proof, general bindings, consumers, and format choice. The 21 gate IDs and GNU body-only null policy are unchanged.
