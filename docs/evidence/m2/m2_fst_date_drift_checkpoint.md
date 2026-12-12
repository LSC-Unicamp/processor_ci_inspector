# M2-OBS saved FST date-drift checkpoint

The two committed 679-byte FST captures have different raw hashes. With the pinned `/usr/bin/fst2vcd`, their 1,077-byte converted VCDs also have different raw hashes. Removing exactly one complete leading `$date ... $end` block from each converted stream leaves **byte-identical** streams with the same pinned SHA-256. This is a saved-artifact diagnosis; the outer Verilator live-adapter pytest remains failed at its raw FST assertion.

## Command and outcome

```sh
PYTHONDONTWRITEBYTECODE=1 python -m pytest -q tests/test_m2_fst_date_drift.py
```

Result: **14 passed in 0.07 s**. The test rehashed both committed FST files and the converter before conversion. Each converter call had a five-second timeout, a 16 KiB stdout file limit, an exit-code check, and an exact raw VCD size and hash check. It used neither a simulator nor a replacement artifact from `/tmp`.

| Saved input or conversion | Size | SHA-256 |
| --- | ---: | --- |
| `tests/fixtures/m2_parity_verilator.fst` | 679 bytes | `150f3c945a6b3bcaeecdba1bd842ec31956128e2f683cd07f9ce30981977e308` |
| `tests/fixtures/m2_verilator_adapter_date.fst` | 679 bytes | `aee93b8170b9385775831145917a12fa4a3263cbb8351386055129025192dff7` |
| `/usr/bin/fst2vcd` | — | `727e1d46c9e0163a2e9fe393dfaab5b73f13915d98d433ffbfc3456ba678c622` |
| Old converted VCD | 1,077 bytes | `0e8a436ffba406b279978ebd20380c2cc3cd6a825d91f117cc99c33bb8b28680` |
| New converted VCD | 1,077 bytes | `32456b93a0920e6f27cd0f6f8f5c9a3dc54d5f3fc2cc8697f2ac740624a022b2` |
| Each VCD after removing only the leading date block | — | `63deda200c5e81a79e1676d475b33b95430184c38dd3a3ace0d4eaddd4dbce12` |

The diagnostic transformation requires ASCII, exactly one `$date`, a closed block at byte zero, then `$version` and `$timescale`. It deletes only the bytes of that block and compares every remaining byte, including whitespace, declarations, identifiers, timescale, timestamps, and events. In-memory controls rejected a missing, duplicate, unclosed, moved, or non-ASCII date; changes to an event value, timestamp, declaration path, identifier, timescale, or declaration whitespace changed the canonical digest. A valid date-only change preserved it. This transformation lives only in the checkpoint test, outside the production FST reader.

## Saved-trace reads

The test reconstructed the reviewed source and instance bindings from the `9e1cb22` fixture provenance, with exact waveform paths, IDs (`-`, `.`, `/`) and indices. It passed the **new raw FST hash and new raw VCD hash separately** to the existing bounded FST reader. All six settled candidates matched:

| Logical field | Index | Trace path suffix | ID | 5,000 ps | 15,000 ps |
| --- | ---: | --- | --- | --- | --- |
| `u_core.internal_word` | — | `u_core.internal_word` | `-` | `00` | `A3` |
| `u_core.words[0]` | 0 | `u_core.words.words[0]` | `.` | `00` | `A3` |
| `u_core.words[1]` | 1 | `u_core.words.words[1]` | `/` | `55` | `5C` |

Each candidate had an exact source digest, path, ID, index, 8-bit width, 1 ps time proof, requested timestamp, and `11111111` known mask. A `ReadOnly` request given only that settled candidate remained `unresolved` with `phase_mismatch` for all six reads.

The saved new-run report hash was `b26315617a5b970ad2afe146f73bc4f064b8331343821425231d23435d959782`; its Cocotb XML passed one case, while the outer pytest failed at the original FST byte pin. See [the live-adapter checkpoint](m2_verilator_live_adapter_checkpoint.md). This check does not prove waveform `ReadOnly` parity or change that failure. `M2-OBS` remains Open for general source bindings, alias and phase proof, unknown FST behavior, NVC, module consumers, and measured format selection. A later phase or default-format decision needs separate bounded evidence.
