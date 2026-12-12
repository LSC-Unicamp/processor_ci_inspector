# M2-OBS same-VHDL cross-format comparison checkpoint

The pure `compare_observations` contract compares two independently selected,
visible waveform `Result` values labelled `fst` and `ghw`. It accepts only the
same logical path, pinned source digest, physical picosecond time, settled
phase, index, width, exact bits and exact known mask. Its output retains both
format labels, observed paths and selection rejection histories. Equality is
logical value parity; it makes no claim that the two physical trace paths are
aliases. A waveform result labelled `ReadOnly` is unresolved.

## Saved artifacts and result

The single focused saved-artifact test verified these byte hashes before
parsing. All eight comparisons passed, using four source-proved internal fields
at 5,000 and 15,000 ps. The NVC VCD parser proved one-femtosecond ticks and
selected the requested physical picosecond time; the GHW parser used the pinned
GHDL `--time-resolution=ps` run argv. The sentinel was `UUUUUUUU` with known
mask `00000000` at both times. Every other vector had mask `11111111`.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| VHDL core literal | pinned | `34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0` |
| VHDL wrapper literal | pinned | `f6e9da8e0522937d504606e5273360d8b85b9ba11d5c7e6fee5608533fb15284` |
| NVC live excerpt | 2,502 | `1a6480e75c4445e38f0fba01e9a89b0c5fb59e5187d012ff5440dfc2a184bdc3` |
| NVC FST | 498 | `7f224614b67459ef52e18b42320362bb01c387c0a29e13cfaeb0010ceaa9f1ca` |
| Committed NVC VCD | 877 | `a9b48640aa7ade225f5132f5cc0e730957cd94d13032976f53b9f58ef6cbfd7b` |
| GHW | 803 | `de5e1f1ab1fb901080288b4822ccc0eac97b43312861045d95dc531e19319427` |
| `/usr/bin/ghwdump` | under 1,000,000 | `e2002e306735e33cff4826e0bb8178ea2c39bac51db6706e6d58c0a4f3cf0206` |
| Hierarchy output | 1,393 | `2896055913ab5fa17a7fc5c76701343827892f56814056b6497f96d4e4f642bf` |
| Timed output | 4,224 | `5caa587de1b3d873aa02d160bde8de46b858ed64e4cacbb36211052f172825a1` |

The two commands executed inside the focused test were:

```sh
/usr/bin/ghwdump -H -t /home/gabcro/orca/workspaces/processor_ci_inspector/inspector-m2-same-vhdl-cross-format/tests/fixtures/m2_parity_ghdl.ghw
/usr/bin/ghwdump -H -T -s /home/gabcro/orca/workspaces/processor_ci_inspector/inspector-m2-same-vhdl-cross-format/tests/fixtures/m2_parity_ghdl.ghw
```

The test passed the accepted GHDL run argv to the parser:

```text
/usr/bin/ghdl -r --std=08 --time-resolution=ps --workdir=sim_build -Psim_build --work=work processorci_top --vpi=/tmp/hdl4b-cocotb-2.1/lib/python3.13/site-packages/cocotb/libs/libcocotbvpi_ghdl.so --wave=trace.ghw
```

The test calls `ghwdump` exactly twice, each with a five-second timeout and
file-size limit: 8,192 bytes for hierarchy and 16,384 for timed output. The
NVC VCD is read from the committed fixture in memory; no FST conversion or
simulation runs. Existing source and excerpt checks prove the four NVC
bindings. The GHW binding uses pinned type, array range and exact ID spans:
`internal_word` #19–#26, `words[0]` #27–#34, `words[1]` #35–#42 and
`sentinel` #43–#50.

The focused command and output were:

```text
PYTHONDONTWRITEBYTECODE=1 python -m pytest -q tests/test_m2_same_vhdl_cross_format_contract.py
..                                                                       [100%]
2 passed in 0.05s
```

Pure negative controls covered absent and unselected results, unsupported and
duplicate labels, changed logical path, source, time, phase, index and width,
changed masks, known bits and unknown symbols, and invalid masks. They also
checked preservation of observed paths and rejected reasons. This is a pinned
same-core check only. `M2-OBS` remains **Open** for general bindings,
live/waveform phase parity, module consumers and measured default selection.
The next slice should address normalized consumer wiring.

Supervisor review added a negative-index refusal to the pure comparison and
reran only the conversion-free negative test: `1 passed, 1 deselected`. The
saved-artifact test was not rerun, so no additional `ghwdump` call was made.
