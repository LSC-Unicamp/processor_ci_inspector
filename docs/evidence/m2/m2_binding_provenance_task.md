# M2-OBS pinned source-to-observation binding check

**Status:** prepared from clean Inspector `0da931d` under the existing frozen
`M2-OBS` row. This is a finite evidence check, not a new gate, a general HDL
binding parser, a default waveform choice, or M3 work. Keep the 21 IDs and
accepted License/HDL decisions unchanged.

## Concrete question

The bounded FST and GHW readers verify trace declarations and values, and
`observation_contract.py` requires a `Binding` with `source_verified=True`.
Their focused callers currently supply that assertion. Can the **two pinned
parity fixtures only** independently justify each requested logical path,
array index and width from the exact core and wrapper bytes, accepted live
handle records, and decoded trace declarations, without using equal values
or similar names as proof of an alias?

## Ownership and pins

- Own only new `tests/test_m2_binding_provenance.py`,
  `tests/fixtures/m2_binding_live_excerpt.json` and
  `docs/m2_binding_provenance_checkpoint.md`. The JSON must be a small,
  attributed extraction of the accepted live checkpoint records, not a copy
  of a disposable absolute path. Do not edit readers, the observation
  contract, `main.py`, module consumers, ledger/checklist, HDL sources,
  external contracts or existing tests. The supervisor handles the ledger.
- Source literals are `SV_CORE`, `SV_WRAPPER`, `VHDL_CORE` and
  `VHDL_WRAPPER` in `tests/test_m2_cross_format_parity.py`. Their accepted
  SHA-256 pins are respectively
  `c5ae5537ca8eebc339b1058ccc6719a87efe3c02a5c64b3d386e3b2fbd510baf`,
  `942c262e5d7090213f904edc7d6336669886969f3c1b62fb8cd7490a76cdc827`,
  `34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0`
  and `f6e9da8e0522937d504606e5273360d8b85b9ba11d5c7e6fee5608533fb15284`.
  Verify these against the actual literal bytes, including wrapper instance
  association, before accepting any fixture mapping.
- The accepted GHDL live checkpoint is `894ada8`, saved report SHA-256
  `9f078744cff7f09e30b00bc6c495e2bdf8e27006f77d67c46fe41d356ec4d19a`,
  and 803-byte GHW SHA-256
  `de5e1f1ab1fb901080288b4822ccc0eac97b43312861045d95dc531e19319427`.
  The accepted Verilator live checkpoint is `9f5bbb2`, saved report SHA-256
  `1da5fda05b2fac7d5ba8a82d7ec6dafcb531a3af84a18f80effcb3901d113fbf`, and 679-byte FST
  SHA-256
  `150f3c945a6b3bcaeecdba1bd842ec31956128e2f683cd07f9ce30981977e308`.
  The source reports are currently under `/tmp/m2-ghdl-live-visibility-run/`
  and `/tmp/m2-verilator-live-visibility-run/`; the committed excerpt and
  source literals must make the focused test independent of `/tmp`.

## Finite acceptance

1. Extract only the accepted visible internal handle facts at 5,000 and
   15,000 ps, with report/source/wrapper/trace digests and original field,
   path, index, width and status. Pin the excerpt's source in its doc. Do not
   turn a saved value equality into path or alias identity.
2. Verify the exact source/wrapper hash and explicit declarations/instance
   relationship for `u_core.internal_word`, `u_core.words[0]`,
   `u_core.words[1]`, and the VHDL-only `u_core.sentinel`. Check declared
   eight-bit width and array bounds 0:1 or 0 to 1. A small exact-fixture
   assertion is sufficient; do not write a general SystemVerilog/VHDL parser.
3. Compare the attributed live path/index/width with the corresponding
   FST/GHW declaration/path/identifier already decoded by the bounded
   readers. Explicitly record the FST `words.words[0..1]` versus Cocotb
   `words[0..1]` path shape, and the GHW element-ID ranges. Accept only
   these source-and-checkpoint-bound mappings. Port-ID sharing or equal bits
   alone is not an alias proof.
4. Exercise wrong core or wrapper bytes, changed instance association,
   swapped indices, a mismatched live path/width, duplicate or missing
   excerpt fields, and wrong trace path/ID as negative controls. Every
   failure must leave binding unverified; no zero/default candidate.
5. Report the exact focused command and counts. Classify this as
   fixture-specific binding evidence only. General generated-wrapper
   mappings, alias identity, `ReadOnly` waveform phase, NVC, production
   consumer/fallback wiring and format choice remain open under `M2-OBS`.

## Resource budget

**Source-only:** one small committed JSON excerpt, focused pure tests and
bounded existing FST/GHW conversion only. No simulator setup/run, no
exclusive simulator slot, no broad pytest or 202-key collection. Wrapper
currently owns the exclusive slot for its VHDL AXI reset check; this task
can run without it. If the saved live reports cannot support a trustworthy
fixture binding after rechecking pins, record the exact blocker and stop.
