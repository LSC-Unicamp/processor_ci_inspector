# M2-OBS bounded NVC FST reader checkpoint

The existing reader now accepts the measured NVC declaration and event subset for the four source-bound internal vectors. It retains the Verilator `1ps` mode and its two-state event rule. NVC uses `1fs`, `vhdl_architecture` scopes, embedded `[7:0]` reference suffixes, and `U` bits. A selected path must be declared once and its ID must occur on no other declaration. Repeated IDs on unselected connected inputs are accepted. Scope, range, and timescale forms cannot be mixed.

## Immutable evidence

| Item | Bytes | SHA-256 |
| --- | ---: | --- |
| `tests/fixtures/m2_parity_nvc_live.fst` | 498 | `7f224614b67459ef52e18b42320362bb01c387c0a29e13cfaeb0010ceaa9f1ca` |
| `tests/fixtures/m2_parity_nvc_live.vcd` | 877 | `a9b48640aa7ade225f5132f5cc0e730957cd94d13032976f53b9f58ef6cbfd7b` |
| `tests/fixtures/m2_nvc_live_excerpt.json` | 2,502 | `1a6480e75c4445e38f0fba01e9a89b0c5fb59e5187d012ff5440dfc2a184bdc3` |
| `/usr/bin/fst2vcd` | bounded by reader | `727e1d46c9e0163a2e9fe393dfaab5b73f13915d98d433ffbfc3456ba678c622` |
| VHDL core literal | source | `34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0` |
| VHDL wrapper literal | source | `f6e9da8e0522937d504606e5273360d8b85b9ba11d5c7e6fee5608533fb15284` |

Bindings come from the accepted provenance test and its pinned excerpt. Selected IDs are `&` for `internal_word[7:0]`, `'` for `words[0][7:0]`, `(` for `words[1][7:0]`, and `)` for `sentinel[7:0]`, all under `processorci_top.u_core`.

## Results

The committed VCD parses all four fields at 5,000 and 15,000 ps. At 5,000 ps the bits are `00000000`, `00000000`, `01010101`, and `UUUUUUUU` in the order above. At 15,000 ps they are `10100011`, `10100011`, `01011100`, and `UUUUUUUU`. The sentinel's known mask is `00000000`; the other masks are `11111111`. NVC candidates carry the exact binding path, ID, index and width, settled phase, raw ticks 5,000,000 or 15,000,000, `time_unit_fs_proofs=(1,)`, and no ps proof. `ReadOnly` selection stays unresolved with `phase_mismatch`.

In-memory mutations reject changed selected paths and IDs, selected width and range, index, timescale, mixed scopes, separated NVC range tokens, duplicate paths, selected ID aliases, malformed `U` bits, unsupported scalar states, wrong vector lengths, repeated selected events, unknown IDs, and missing prior values. The provider selects the pinned sentinel bits and mask; a simulated reader failure retains `reader_reason` separately from selection's `no_candidate` rejection.

Commands run:

```sh
sha256sum tests/fixtures/m2_parity_nvc_live.fst tests/fixtures/m2_parity_nvc_live.vcd /usr/bin/fst2vcd
python -m pytest -q tests/test_m2_nvc_fst_reader.py
python -m pytest -q tests/test_m2_nvc_fst_reader.py -k 'not pinned_reader_and_provider'
python -m pytest -q tests/test_fst_observation_reader.py tests/test_observation_contract.py tests/test_observation_provider.py
python -m pytest -q tests/test_m2_nvc_fst_reader.py -k 'not pinned_reader_and_provider' tests/test_fst_observation_reader.py tests/test_observation_contract.py tests/test_observation_provider.py
git diff --check
```

The first focused run after collection had 21 passes and two test expectation failures; the expectations were corrected. The subsequent in-memory run passed 22 tests, and the final combined in-memory and compatibility run passed 90 with the two-conversion case deselected. The pinned reader/provider case passed in that first focused run, using exactly two conversions. No simulator ran. No Verilator incompatibility appeared, and no production change was needed outside the reader.

This proves settled-at-timestamp values for the four pinned bindings only. General generated-wrapper binding, shared selected aliases, waveform `ReadOnly` or delta equivalence, module consumers, and a default capture format remain open under M2-OBS.
