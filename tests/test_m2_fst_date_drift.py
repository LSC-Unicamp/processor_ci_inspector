"""Source-only comparison of the two pinned M2 Verilator FST captures."""

from dataclasses import replace
import hashlib
from pathlib import Path
import re
import resource
import signal
import subprocess
import tempfile

import pytest

from src.fst_observation_reader import read_observation
from src.observation_contract import Request, select_observation
from test_m2_binding_provenance import EXCERPT, bind, literals, load_excerpt


ROOT = Path(__file__).resolve().parents[1]
CONVERTER = Path("/usr/bin/fst2vcd")
CONVERTER_HASH = "727e1d46c9e0163a2e9fe393dfaab5b73f13915d98d433ffbfc3456ba678c622"
FST = {
    "old": (ROOT / "tests/fixtures/m2_parity_verilator.fst",
            "150f3c945a6b3bcaeecdba1bd842ec31956128e2f683cd07f9ce30981977e308",
            "0e8a436ffba406b279978ebd20380c2cc3cd6a825d91f117cc99c33bb8b28680"),
    "new": (ROOT / "tests/fixtures/m2_verilator_adapter_date.fst",
            "aee93b8170b9385775831145917a12fa4a3263cbb8351386055129025192dff7",
            "32456b93a0920e6f27cd0f6f8f5c9a3dc54d5f3fc2cc8697f2ac740624a022b2"),
}
CANONICAL_HASH = "63deda200c5e81a79e1676d475b33b95430184c38dd3a3ace0d4eaddd4dbce12"
FIELDS = ("internal_word", "words[0]", "words[1]")
BITS = {5000: ("00000000", "00000000", "01010101"),
        15000: ("10100011", "10100011", "01011100")}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def without_header_date(data):
    """Remove one complete leading date block, and no other bytes."""
    data.decode("ascii")
    assert data.count(b"$date") == 1, "missing or duplicate date"
    match = re.match(rb"\A\$date[ \t]*\r?\n[^$]*\$end\r?\n", data)
    assert match is not None, "date must be complete and first"
    remaining = data[match.end():]
    assert re.match(rb"\A\$version[ \t\r\n]+[^$]*\$end[ \t\r\n]+"
                    rb"\$timescale[ \t\r\n]+[^$]*\$end(?:[ \t\r\n]|\Z)",
                    remaining), "version and timescale must follow date"
    return remaining


def _limit_stdout():
    resource.setrlimit(resource.RLIMIT_FSIZE, (16384, 16384))


def convert(path):
    with tempfile.TemporaryFile() as output:
        run = subprocess.run((str(CONVERTER), str(path)), stdout=output,
                             stderr=subprocess.PIPE, timeout=5, check=False,
                             preexec_fn=_limit_stdout)
        assert run.returncode != -signal.SIGXFSZ, "converter output exceeds 16 KiB"
        assert run.returncode == 0, f"converter exited {run.returncode}: {run.stderr[:200]!r}"
        assert output.tell() <= 16384, "converter output exceeds 16 KiB"
        output.seek(0)
        data = output.read(16385)
        assert len(data) <= 16384
        return data


@pytest.fixture(scope="module")
def saved_vcd():
    assert CONVERTER.is_file()
    assert digest(CONVERTER.read_bytes()) == CONVERTER_HASH
    # Rehash both saved FSTs before either conversion.
    for path, fst_hash, _ in FST.values():
        assert path.is_file()
        assert path.stat().st_size == 679
        assert digest(path.read_bytes()) == fst_hash
    streams = {}
    for label, (path, _, vcd_hash) in FST.items():
        data = convert(path)
        assert len(data) == 1077
        assert digest(data) == vcd_hash
        streams[label] = data
    return streams


def test_exact_saved_pair_differs_only_in_header_date(saved_vcd):
    old = without_header_date(saved_vcd["old"])
    new = without_header_date(saved_vcd["new"])
    assert digest(old) == digest(new) == CANONICAL_HASH
    assert old == new
    assert saved_vcd["old"] != saved_vcd["new"]


@pytest.mark.parametrize("mutation", (
    "missing", "duplicate", "unclosed", "moved", "non_ascii", "event",
    "timestamp", "path", "identifier", "timescale", "whitespace",
))
def test_date_normalization_rejects_other_changes(saved_vcd, mutation):
    original = saved_vcd["old"]
    date_end = re.match(rb"\A\$date[ \t]*\r?\n[^$]*\$end\r?\n", original).end()
    date = original[:date_end]
    tail = original[date_end:]
    if mutation == "missing":
        changed = tail
    elif mutation == "duplicate":
        changed = date + original
    elif mutation == "unclosed":
        changed = original.replace(b"$end\n$version", b"$version", 1)
    elif mutation == "moved":
        changed = tail.replace(b"$timescale", date + b"$timescale", 1)
    elif mutation == "non_ascii":
        changed = original.replace(b"Sat", b"\xffat", 1)
    else:
        before, after = {
            "event": (b"b01011100 /", b"b01011101 /"),
            "timestamp": (b"#15000", b"#15001"),
            "path": (b"internal_word [7:0]", b"internal_wore [7:0]"),
            "identifier": (b"logic 8 - internal_word", b"logic 8 @ internal_word"),
            "timescale": (b"\t1ps\n", b"\t2ps\n"),
            "whitespace": (b"$scope module $rootio", b"$scope  module $rootio"),
        }[mutation]
        assert original.count(before) == 1
        changed = original.replace(before, after, 1)
    if mutation in {"missing", "duplicate", "unclosed", "moved", "non_ascii"}:
        with pytest.raises((AssertionError, UnicodeDecodeError)):
            without_header_date(changed)
    else:
        assert digest(without_header_date(changed)) != CANONICAL_HASH
        assert without_header_date(changed) != without_header_date(original)


def test_date_only_change_preserves_canonical_bytes(saved_vcd):
    changed = saved_vcd["old"].replace(b"Sat Dec 12 05:47:17 2026",
                                     b"Sun Dec 13 05:47:17 2026", 1)
    assert changed != saved_vcd["old"]
    assert without_header_date(changed) == without_header_date(saved_vcd["old"])
    assert digest(without_header_date(changed)) == CANONICAL_HASH


def test_new_saved_trace_six_settled_reads_and_readonly_rejection(saved_vcd, tmp_path):
    assert digest(saved_vcd["new"]) == FST["new"][2]
    run = load_excerpt(EXCERPT.read_text())["runs"]["verilator"]
    source = literals()
    core = tmp_path / "parity_core.sv"
    core.write_bytes(source["SV_CORE"])
    for tick, expected in BITS.items():
        for field, bits in zip(FIELDS, expected):
            binding = bind("verilator", run, field, source["SV_CORE"], source["SV_WRAPPER"])
            assert binding is not None and binding.source_verified
            request = Request(binding.logical_path, binding.source_digest, tick,
                              "settled-at-timestamp", binding.index, 8)
            read = read_observation(request, binding, core, FST["new"][0],
                                    binding.source_digest, FST["new"][1], FST["new"][2])
            assert read.reason is None and read.candidate is not None
            candidate = read.candidate
            assert (candidate.source, candidate.source_digest, candidate.observed_path,
                    candidate.element_ids, candidate.index, candidate.width, candidate.time_ps,
                    candidate.phase, candidate.phase_verified, candidate.bits,
                    candidate.time_unit_ps_proofs, candidate.time_ticks) == (
                    "waveform", binding.source_digest, binding.waveform_path,
                    binding.waveform_element_ids, binding.index, 8, tick,
                    "settled-at-timestamp", True, bits, (1,), tick)
            selected = select_observation(request, binding, (candidate,))
            assert selected.selected_source == "waveform"
            assert selected.bits == bits and selected.known_mask == "11111111"
            readonly = select_observation(replace(request, phase="ReadOnly"), binding, (candidate,))
            assert readonly.selected_source == "unresolved"
            assert [(x.source, x.reason) for x in readonly.rejected] == [("waveform", "phase_mismatch")]
