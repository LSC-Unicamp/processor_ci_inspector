# M2-OBS bounded reader and live fallback composition

`src/observation_provider.py` accepts an explicit `capture_format` (`fst`,
`ghw`, or `None`), one matching `FstCapture` or `GhwCapture` with all file and
pin fields, a `Request`, a `Binding`, and an optional `Candidate` from a
separate live capture. It dispatches only to the named bounded reader. The
return value carries `reader_reason` separately from the selection contract's
`selection.rejected` reasons. Missing capture, unknown format, mismatched
capture type, incomplete metadata, and `source_verified=False` produce
unresolved results. A valid capture whose reader fails may still select a
separately phase-verified live candidate; its reader failure remains visible.

The provider accepts caller-supplied `Binding` values, but a caller's
`source_verified=True` is not independent source or instance proof. The test
bindings come from the finite source, wrapper, live-path, trace-path, and
identifier checks in `tests/test_m2_binding_provenance.py` and its attributed
`tests/fixtures/m2_binding_live_excerpt.json`. They establish these pinned
fixture paths only. The test's separately supplied live `Candidate` uses
the `ReadOnly` bits recorded in the accepted same-run Cocotb reports:
SV report SHA-256 `1da5fda05b2fac7d5ba8a82d7ec6dafcb531a3af84a18f80effcb3901d113fbf`
and GHDL report SHA-256
`9f078744cff7f09e30b00bc6c495e2bdf8e27006f77d67c46fe41d356ec4d19a`.
The attributed excerpt preserves live path, index, width, and visibility
metadata but omits bits and phase. The test encodes the saved report bits as
finite fixtures and supplies `phase_verified=True` as a limited assertion
about those recorded Cocotb `ReadOnly` observations. It does not read the
uncommitted reports during testing. The provider has no production live
capture adapter and is not suitable for general production consumers yet.

The committed parity sources and traces were used without simulator runs.
The SV core, FST, and converted VCD SHA-256 values are respectively
`c5ae5537ca8eebc339b1058ccc6719a87efe3c02a5c64b3d386e3b2fbd510baf`,
`150f3c945a6b3bcaeecdba1bd842ec31956128e2f683cd07f9ce30981977e308`, and
`0e8a436ffba406b279978ebd20380c2cc3cd6a825d91f117cc99c33bb8b28680`.
The VHDL core, GHW, hierarchy output, and timed output SHA-256 values are
respectively
`34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0`,
`de5e1f1ab1fb901080288b4822ccc0eac97b43312861045d95dc531e19319427`,
`2896055913ab5fa17a7fc5c76701343827892f56814056b6497f96d4e4f642bf`, and
`5caa587de1b3d873aa02d160bde8de46b858ed64e4cacbb36211052f172825a1`.
GHW physical time is supplied only by the captured `ghdl -r
--time-resolution=ps --wave=trace.ghw` argv documented in
`docs/m2_ghw_reader_checkpoint.md`.

The focused test covers 5,000 and 15,000 ps for each frontend's internal
eight-bit vector and `words[0]`/`words[1]`, plus the GHW `U` sentinel.
Settled requests select the pinned waveform bits and known masks. `ReadOnly`
requests with waveform evidence alone remain unresolved with
`phase_mismatch`; a separately supplied matching live candidate selects as
`live`. It also checks a missing live handle, same-phase value conflict,
wrong live path/index/source digest, wrong trace pin, absent GHDL time
resolution, malformed reader output, missing capture, unknown format, and
reader/contract reasons together. No saved waveform is asserted to represent
Cocotb's `ReadOnly` delta, and equal values or port IDs do not establish alias
identity. The fixed 21 IDs and accepted GNU-null policy are untouched.

General generated-wrapper mapping, NVC decoding, cross-format unknown
behavior, transition queries, measured default and cost, a general
source-verified binding mechanism, and a production live-candidate adapter
remain open under `M2-OBS`. This composition does not wire GPR, interface,
Datapath, Forwarding, or ISA consumers or enter M3.

Verification: `python -m pytest -q tests/test_observation_provider.py
tests/test_observation_contract.py tests/test_fst_observation_reader.py
tests/test_ghw_observation_reader.py tests/test_m2_binding_provenance.py`.
