# M2-OBS real Ibex public binding admission checkpoint

The pinned Ibex case now passes through public `admit_binding` in
`tests/test_m2_ibex_public_binding_admission.py`. This is a source-only review of
the existing capture, not a new simulation or conversion. It admits one
fixture-specific `Binding(source_verified=True)` for 32-bit
`Processor.instr_addr_o`, with live and waveform path
`processorci_top.Processor.instr_addr_o` and waveform element ID `J#`.
The extracted `SourceSelection` alone remains unresolved with
`missing_evidence`.

The test rehashes the excerpt (`8838f2e1aa80b312248856f78ff598fd9c77b433e1f2995eabddbafe707eb501`),
and the actual saved `live.jsonl` (`b6584e08f74ea4983da11c2ab27e623d6a2058eb8fda76c69fa10b96cd14e4f4`),
`dump.fst` (`a39e8157de8c8535e6992b9304f0c5ef6d5d1f593cdc7745a6495788fdccb5b2`),
`dump.vcd` (`824ac4489feed7881bb8c3d64d264c3269b596dcdc4fc7a3fde163ea0aadae53`),
and passing `cocotb.xml` (`4c59fc8f19c44bbbfc201d7d5b4d3f50cf4c33ad94d7b21c55ca188db68efae9`).
The raw files are under `/tmp/m2-ibex-live-fst-49977827/`; if any is
missing, the case is unsupported and cannot produce a binding. The complete
saved VCD has 3,302 declarations, one selected 32-bit `[31:0]` declaration,
and a globally unique selected ID `J#`. Its sole selected event sets the
all-known value `0x80` at 0 ps, still the last selected value at 5,000 and
15,000 ps. The two separately saved live rows have those exact times,
`ReadOnly` phase, selected path, range, width, bits, and all-known masks;
they match the excerpt. The source extractor checks the pinned core, wrapper,
config, and exact recorded Verilator `-E` bytes, including the wrapper
`.instr_addr_o(core_addr)` association, before any review record is made.

The test rejects altered source or preprocessing pins, live path, range,
width, index, phase or time attribution, trace path, ID, range or event,
duplicate selected ID, missing or false independent review, and mismatched
capture pins. Mutated raw artifacts are rehashed in the control test so the
structural checks also have to reject them. The public admission function
validates the constructed records and explicit review; it does not itself
read or hash files or verify a reviewer's assertion.

The address is constant at both checkpoints. Matching settled waveform and
live values do not prove waveform `ReadOnly` or delta equivalence, physical
alias identity, general wrapper binding, consumer behavior, ISA correctness,
or a production trace format or default. Earlier failed and limited evidence
stands. **M2-OBS remains Open**, with the fixed 21 gate IDs and 17 unresolved
License mains.

## Verification

All commands ran from the repository root. No HDL tool or converter ran.

| Command | Result |
| --- | --- |
| `sha256sum tests/fixtures/m2_ibex_binding_excerpt.json /tmp/m2-ibex-live-fst-49977827/{live.jsonl,dump.fst,dump.vcd,cocotb.xml}` | All five hashes matched the pins above. |
| `python -m pytest -q tests/test_m2_ibex_public_binding_admission.py tests/test_m2_real_sv_source_association.py tests/test_m2_binding_admission.py tests/test_m2_ibex_live_fst_binding.py` | 49 passed in 0.42 s (before the final mutation-control strengthening). |
| `python -m pytest -q tests/test_m2_ibex_public_binding_admission.py` | 22 passed in 0.21 s after the final controls. |
| `python -m py_compile tests/test_m2_ibex_public_binding_admission.py` | Passed. |
| `git diff --cached --check` | Passed. |
