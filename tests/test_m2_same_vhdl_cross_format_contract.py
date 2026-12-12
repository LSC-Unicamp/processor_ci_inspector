"""Pinned, conversion-free same-VHDL FST/GHW selection comparison."""

from dataclasses import replace
import hashlib
import importlib.util
from pathlib import Path
import resource
import subprocess
import tempfile

from src.fst_observation_reader import parse_vcd
from src.ghw_observation_reader import parse_listings
from src.observation_contract import Binding, Rejection, Request, Result, select_observation
from src.observation_parity import LabelledResult, compare_observations


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "m2_nvc_provenance_for_cross_format", ROOT / "tests/test_m2_nvc_binding_provenance.py")
assert spec and spec.loader
provenance = importlib.util.module_from_spec(spec)
spec.loader.exec_module(provenance)
FIXTURES = ROOT / "tests/fixtures"
GHW = FIXTURES / "m2_parity_ghdl.ghw"
GHW_PIN = "de5e1f1ab1fb901080288b4822ccc0eac97b43312861045d95dc531e19319427"
GHWDUMP = Path("/usr/bin/ghwdump")
GHWDUMP_PIN = "e2002e306735e33cff4826e0bb8178ea2c39bac51db6706e6d58c0a4f3cf0206"
HIERARCHY_PIN = "2896055913ab5fa17a7fc5c76701343827892f56814056b6497f96d4e4f642bf"
TIMED_PIN = "5caa587de1b3d873aa02d160bde8de46b858ed64e4cacbb36211052f172825a1"
ARGV = ("/usr/bin/ghdl", "-r", "--std=08", "--time-resolution=ps",
        "--workdir=sim_build", "-Psim_build", "--work=work", "processorci_top",
        "--vpi=/tmp/hdl4b-cocotb-2.1/lib/python3.13/site-packages/cocotb/libs/libcocotbvpi_ghdl.so",
        "--wave=trace.ghw")
FIELDS = {"internal_word": (None, "internal_word", 19),
          "words[0]": (0, "words", 27),
          "words[1]": (1, "words", 35),
          "sentinel": (None, "sentinel", 43)}
EXPECTED = {
    5000: ("00000000", "00000000", "01010101", "UUUUUUUU"),
    15000: ("10100011", "10100011", "01011100", "UUUUUUUU"),
}


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def dump(flags: tuple[str, ...], limit: int) -> bytes:
    with tempfile.TemporaryFile() as output:
        def cap_output():
            resource.setrlimit(resource.RLIMIT_FSIZE, (limit, limit))
        proc = subprocess.run((str(GHWDUMP), *flags, str(GHW)), stdout=output,
                              stderr=subprocess.PIPE, timeout=5, check=False,
                              preexec_fn=cap_output)
        assert proc.returncode == 0 and output.tell() < limit, proc.stderr
        output.seek(0)
        return output.read(limit + 1)


def test_pinned_eight_cross_format_pairs():
    core, wrapper = provenance.literals()
    assert (digest(core), digest(wrapper)) == (provenance.SOURCE_PIN, provenance.WRAPPER_PIN)
    assert provenance.source_ok(core, wrapper)
    excerpt = (FIXTURES / "m2_nvc_live_excerpt.json").read_bytes()
    fst = (FIXTURES / "m2_parity_nvc_live.fst").read_bytes()
    vcd = (FIXTURES / "m2_parity_nvc_live.vcd").read_bytes()
    ghw = GHW.read_bytes()
    assert (len(excerpt), digest(excerpt)) == (2502, provenance.EXCERPT_PIN)
    assert (len(fst), digest(fst)) == (498, provenance.TRACE_PIN)
    assert (len(vcd), digest(vcd)) == (877, provenance.VCD_PIN)
    assert (len(ghw), digest(ghw)) == (803, GHW_PIN)
    run = provenance.load_excerpt(excerpt)
    declarations = provenance.parse_declarations(vcd)
    assert provenance.excerpt_ok(run) and provenance.trace_ok(declarations)
    assert GHWDUMP.stat().st_size < 1_000_000
    assert digest(GHWDUMP.read_bytes()) == GHWDUMP_PIN
    hierarchy = dump(("-H", "-t"), 8192)
    timed = dump(("-H", "-T", "-s"), 16384)
    assert (len(hierarchy), digest(hierarchy)) == (1393, HIERARCHY_PIN)
    assert (len(timed), digest(timed)) == (4224, TIMED_PIN)

    pairs = []
    for time_ps, expected_values in EXPECTED.items():
        for (field, (index, ghw_name, first_id)), expected in zip(FIELDS.items(), expected_values):
            fst_binding = provenance.bind(field, time_ps, core, wrapper, run, declarations)
            assert fst_binding is not None and fst_binding.source_verified
            request = Request(fst_binding.logical_path, provenance.SOURCE_PIN, time_ps,
                              "settled-at-timestamp", index, 8)
            ghw_binding = Binding(request.logical_path, request.source_digest, index, 8,
                                  fst_binding.live_path, f"/processorci_top/u_core/{ghw_name}",
                                  tuple(f"#{i}" for i in range(first_id, first_id + 8)), True)
            nvc = parse_vcd(vcd, request, fst_binding)
            ghdl = parse_listings(hierarchy, timed, request, ghw_binding, ARGV)
            assert nvc.reason is ghdl.reason is None
            assert nvc.candidate is not None and ghdl.candidate is not None
            assert (nvc.candidate.time_ticks, nvc.candidate.time_unit_fs_proofs) == (time_ps * 1000, (1,))
            assert (ghdl.candidate.time_ticks, ghdl.candidate.time_unit_ps_proofs) == (time_ps, (1,))
            fst_result = select_observation(request, fst_binding, (nvc.candidate,))
            ghw_result = select_observation(request, ghw_binding, (ghdl.candidate,))
            mask = "00000000" if field == "sentinel" else "11111111"
            assert (fst_result.bits, fst_result.known_mask) == (expected, mask)
            assert (ghw_result.bits, ghw_result.known_mask) == (expected, mask)
            comparison = compare_observations(LabelledResult("fst", fst_result),
                                              LabelledResult("ghw", ghw_result))
            assert (comparison.status, comparison.reason) == ("equal", None)
            assert (comparison.left_observed_path, comparison.right_observed_path) == (
                fst_binding.waveform_path, ghw_binding.waveform_path)
            assert comparison.left_observed_path != comparison.right_observed_path
            pairs.append(comparison)
    assert len(pairs) == 8


def selected(bits="00000000", **changes):
    base = Result("u_core.internal_word", provenance.SOURCE_PIN, 5000,
                  "settled-at-timestamp", None, 8, "waveform", "visible",
                  "processorci_top.u_core.internal_word[7:0]", bits,
                  "".join("1" if bit in "01" else "0" for bit in bits),
                  (Rejection("live", "phase_mismatch"),))
    return replace(base, **changes)


def test_pure_comparison_negative_controls():
    fst, ghw = selected(), selected(observed_path="/processorci_top/u_core/internal_word")
    def check(reason, left=fst, right=ghw, left_label="fst", right_label="ghw"):
        outcome = compare_observations(LabelledResult(left_label, left), LabelledResult(right_label, right))
        assert (outcome.status, outcome.reason) == ("unresolved", reason)
        assert (outcome.left_observed_path, outcome.right_observed_path) == (
            left.observed_path if left else None, right.observed_path if right else None)
        assert outcome.left_rejected == (left.rejected if left else ())
        assert outcome.right_rejected == (right.rejected if right else ())
    check("absent_result", right=None)
    check("unselected_result", right=replace(ghw, selected_source="unresolved"))
    check("unselected_result", right=replace(ghw, selected_source="live"))
    check("unselected_result", right=replace(ghw, visibility="unresolved"))
    check("unsupported_format", right_label="vcd")
    check("duplicate_format", right_label="fst")
    check("logical_path_mismatch", right=replace(ghw, logical_path="u_core.other"))
    check("source_mismatch", right=replace(ghw, source_digest="0" * 64))
    check("time_mismatch", right=replace(ghw, time_ps=15000))
    check("phase_mismatch", right=replace(ghw, phase="ReadOnly"))
    check("index_mismatch", right=replace(ghw, index=0))
    check("invalid_result", right=replace(ghw, index=-1))
    check("width_mismatch", right=replace(ghw, width=9, bits="000000000", known_mask="111111111"))
    check("known_mask_mismatch", right=replace(ghw, known_mask="01111111"))
    check("known_bits_mismatch", right=replace(ghw, bits="10000000"))
    check("unknown_symbols_mismatch", left=selected("UUUUUUUU"),
          right=selected("XUUUUUUU", observed_path=ghw.observed_path))
    check("invalid_result", right=replace(ghw, known_mask="1111111Q"))
    assert compare_observations(LabelledResult("ghw", ghw), LabelledResult("fst", fst)).status == "equal"
