# M2-OBS bounded GHW reader candidate

**Status:** prepared under frozen `M2-OBS` from clean Inspector `2171a4a`
or a clean descendant. This is one decoder-to-contract slice for the
measured GHDL subset, not a new gate, format default, full phase reader,
or M3 entry. Keep the 21 fixed IDs, accepted HDL/License rows and GNU
body-only null policy unchanged.

## Concrete question

The accepted GHDL live checkpoint `894ada8` observed four internal values
at 5,000 and 15,000 ps, including an unassigned `U` sentinel. Its same-run
GHW contains those values, but installed `ghwdump` prints an unreliable
`fs` suffix and omitted a separately demonstrated same-timestamp delta
transient (`5765eba`). The fallback contract `796f159` and bounded FST
candidate `f5e2899` now exist. Can a bounded GHW adapter verify the
GHW hierarchy/type/element mapping, obtain physical time only from the
captured `ghdl -r --time-resolution=ps` invocation, preserve unknown bits,
and produce honest `settled-at-timestamp` candidates for the contract?

## Ownership and exact pins

- Own only new `src/ghw_observation_reader.py`,
  `tests/test_ghw_observation_reader.py`,
  `tests/fixtures/m2_parity_ghdl.ghw` (803-byte byte-for-byte copy of
  the accepted saved trace), and `docs/m2_ghw_reader_checkpoint.md`.
  Do not edit existing observation contract/FST reader, `main.py`, other
  readers/tests/docs, ledger/checklist, source checkouts or external
  contracts. Do not wire module consumers.
- Source is `VHDL_CORE` in `tests/test_m2_cross_format_parity.py`, SHA-256
  `34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0`.
  GHW SHA-256 is
  `de5e1f1ab1fb901080288b4822ccc0eac97b43312861045d95dc531e19319427`.
  On this host `/usr/bin/ghwdump` SHA-256 is
  `e2002e306735e33cff4826e0bb8178ea2c39bac51db6706e6d58c0a4f3cf0206`;
  it offers no reliable version string. The accepted hierarchy command
  `ghwdump -H -t` produced 1,393 bytes, SHA-256
  `2896055913ab5fa17a7fc5c76701343827892f56814056b6497f96d4e4f642bf`;
  the timed command `ghwdump -H -T -s` produced 4,224 bytes, SHA-256
  `5caa587de1b3d873aa02d160bde8de46b858ed64e4cacbb36211052f172825a1`.
  Use these values in focused tests, not as hardcoded production fixture
  identity. A different or unavailable converter is an explicit unsupported
  dependency for this pinned check.

## Finite acceptance

- The adapter takes a `Request`, caller-verified `Binding`, actual source
  and GHW paths, caller-pinned SHA-256 hashes for those files and both
  reader outputs, and captured effective GHDL run argv. Rehash actual
  bytes before reading; bound source/GHW/output sizes and each subprocess
  runtime. Never use `ghwdump`'s printed `fs` suffix as the physical unit.
  Require exactly one valid `--time-resolution=ps` in the captured `ghdl -r`
  argv, with no conflicting unit flag; absent/conflicting/unsupported units
  produce no timed candidate.
- Parse only the measured `std_ulogic_vector (7 downto 0)` and
  `word_array (0 to 1)` subset. Verify a unique exact hierarchy path,
  signal type, eight-bit element span, MSB-first order, source-bound array
  index and exact numbered element IDs against the `Binding`. Preserve
  port-ID sharing as an observed alias clue only; do not derive a source
  alias or treat equal values as identity. Reject missing/duplicate paths,
  type/range/span conflicts and ambiguous IDs.
- For `internal_word`, `words(0)`, `words(1)` and `sentinel`, reconstruct
  values at 5,000 and 15,000 ps from the **same-run** timed output and
  verify 8/8 accepted checkpoint values: `00/00/55/U` at 5 ns and
  `A3/A3/5C/U` at 15 ns. The sentinel must remain `UUUUUUUU` with known
  mask `00000000`; only `0/1` bits are known. Produce `Candidate` with
  actual path/IDs, raw tick, physical `time_ps`, and verified
  `settled-at-timestamp` phase only. Pass it to `select_observation` in
  focused tests; a `ReadOnly` request with GHW alone stays unresolved.
- The saved GHW has two `Time is 0 fs` sections. A query whose relevant
  tick has duplicate sections must return explicit ambiguity rather than
  silently selecting one. Add small in-memory negative listings for
  missing/conflicting time unit, duplicate/missing hierarchy path or
  selected ID, wrong array range/width/bit order, missing selected value,
  malformed logic state, duplicate requested-time section, truncated
  output, and wrong source/GHW/output digest. Conversion failure, timeout
  and size limits return reasoned unresolved results, never zero or a stale
  previous section. Distinguish parser error from a genuinely absent
  signal. Synthetic negatives are not observed backend defects.
- Document exact tool commands, hashes, positive/negative outcomes and
  limits. Keep `M2-OBS` Open: this adapter does not prove delta/ReadOnly
  equivalence, general alias mapping, NVC format behavior, arbitrary GHW
  types, consumer wiring, or a default format.

## Resource budget

**Source-only:** one committed 803-byte GHW fixture, bounded read-only
`ghwdump` calls and in-memory negative listings. No GHDL compile/run,
no simulator slot, no broad pytest or 202-key collection. Run only focused
reader/contract tests plus diff/syntax checks. Coordinate any later heavy
M2 run separately with Wrapper. If the installed tool cannot establish
the measured subset safely, report the exact blocker rather than adding
an unbounded general parser.
