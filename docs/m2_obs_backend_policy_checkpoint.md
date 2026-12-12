# M2-OBS deterministic backend policy checkpoint

The public `route_observation` policy chooses FST for explicit Verilator and NVC settled requests and GHW for explicit GHDL settled requests. These choices follow the measured, pinned reader profiles for correctness. VCD is diagnostic conversion output only. The policy provides no implicit simulator or production trace default and makes no cost optimum claim.

`ReadOnly` selects only a separately supplied, phase-verified live candidate through `select_observation`, without opening a waveform reader even when capture metadata is present. A settled request uses the exact matching capture metadata type and the existing finite provider/reader. A reader failure or absent capture can leave a separately verified same-phase live candidate selected. Wrong capture type, unsupported phase/simulator, unverified binding, rejected evidence and conflicts remain unresolved. The result reports the selected waveform format or `None`, selected source, policy/reader reason, and the normalized contract `Result`; reader failures remain separate from contract rejection entries.

Pure routing tests cover all three simulator formats, `ReadOnly` reader avoidance, waveform-only `ReadOnly` rejection, missing metadata, reader failure, malformed live evidence, wrong capture type, conflicting values, source/path/index/width/time/phase rejection, and a GHDL `U` sentinel with a zero known mask. The saved PicoRV32 source-bound normalized live `mem_addr` candidate selects as a `ReadOnly` address input of 4. This is address-input evidence only. It establishes no waveform delta equivalence, physical alias, general wrapper binding, GPR/Datapath result, signature, or ISA behavior.

Validation commands:

```sh
python -m pytest -q tests/test_m2_observation_backend_policy.py tests/test_observation_provider.py tests/test_observation_contract.py
python -m py_compile src/observation_backend_policy.py tests/test_m2_observation_backend_policy.py
git diff --check
```

The worker's first command passed 57 tests. Supervisor review added a non-string simulator guard, then reran the same focused command: 58 passed. The format cost evidence remains limited to the tiny Verilator fixture already described in `docs/m2_obs_bounded_backend_acceptance.md`; GHDL and NVC cost comparisons are unmeasured. M2-OBS remains Open with 21 fixed IDs and 17 unresolved License mains pending the remaining review and gate updates.
