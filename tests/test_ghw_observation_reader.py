"""Source-only checkpoint for the measured GHDL GHW subset."""

import ast
from dataclasses import replace
import hashlib
from pathlib import Path
import subprocess

import pytest

from src.ghw_observation_reader import (
    CONVERTER, MAX_GHW, MAX_HIERARCHY, MAX_TIMED, parse_listings, read_observation,
)
from src.observation_contract import Binding, Request, select_observation


ROOT = Path(__file__).resolve().parents[1]
SOURCE_FILE = ROOT / "tests/test_m2_cross_format_parity.py"
GHW_FILE = ROOT / "tests/fixtures/m2_parity_ghdl.ghw"
SOURCE_HASH = "34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0"
GHW_HASH = "de5e1f1ab1fb901080288b4822ccc0eac97b43312861045d95dc531e19319427"
HIERARCHY_HASH = "2896055913ab5fa17a7fc5c76701343827892f56814056b6497f96d4e4f642bf"
TIMED_HASH = "5caa587de1b3d873aa02d160bde8de46b858ed64e4cacbb36211052f172825a1"
CONVERTER_HASH = "e2002e306735e33cff4826e0bb8178ea2c39bac51db6706e6d58c0a4f3cf0206"
ARGV = (
    "/usr/bin/ghdl", "-r", "--std=08", "--time-resolution=ps",
    "--workdir=sim_build", "-Psim_build", "--work=work", "processorci_top",
    "--vpi=/tmp/hdl4b-cocotb-2.1/lib/python3.13/site-packages/cocotb/libs/libcocotbvpi_ghdl.so",
    "--wave=trace.ghw",
)
ROWS = (
    ("internal_word", None, "internal_word", 19, "00000000", "10100011"),
    ("words[0]", 0, "words", 27, "00000000", "10100011"),
    ("words[1]", 1, "words", 35, "01010101", "01011100"),
    ("sentinel", None, "sentinel", 43, "UUUUUUUU", "UUUUUUUU"),
)


def source_bytes():
    tree = ast.parse(SOURCE_FILE.read_text())
    assignment = next(node for node in tree.body if isinstance(node, ast.Assign)
                      and any(isinstance(target, ast.Name) and target.id == "VHDL_CORE"
                              for target in node.targets))
    return ast.literal_eval(assignment.value).encode()


def row_case(row=ROWS[0], time_ps=5000):
    label, index, name, first_id, _, _ = row
    logical = f"u_core.{label}"
    path = f"/processorci_top/u_core/{name}"
    ids = tuple(f"#{i}" for i in range(first_id, first_id + 8))
    request = Request(logical, SOURCE_HASH, time_ps, "settled-at-timestamp", index, 8)
    binding = Binding(logical, SOURCE_HASH, index, 8,
                      f"processorci_top.u_core.{label}", path, ids, True)
    return request, binding


@pytest.fixture(scope="module")
def listings():
    assert hashlib.sha256(CONVERTER.read_bytes()).hexdigest() == CONVERTER_HASH
    assert GHW_FILE.stat().st_size == 803
    assert hashlib.sha256(GHW_FILE.read_bytes()).hexdigest() == GHW_HASH
    hierarchy = subprocess.check_output((str(CONVERTER), "-H", "-t", str(GHW_FILE)), timeout=5)
    timed = subprocess.check_output((str(CONVERTER), "-H", "-T", "-s", str(GHW_FILE)), timeout=5)
    assert (len(hierarchy), hashlib.sha256(hierarchy).hexdigest()) == (1393, HIERARCHY_HASH)
    assert (len(timed), hashlib.sha256(timed).hexdigest()) == (4224, TIMED_HASH)
    return hierarchy, timed


@pytest.mark.parametrize("row", ROWS)
@pytest.mark.parametrize("time_ps", (5000, 15000))
def test_saved_trace_values_and_contract(tmp_path, listings, row, time_ps):
    assert hashlib.sha256(source_bytes()).hexdigest() == SOURCE_HASH
    source_file = tmp_path / "parity_core.vhd"
    source_file.write_bytes(source_bytes())
    request, binding = row_case(row, time_ps)
    result = read_observation(request, binding, source_file, GHW_FILE,
                              SOURCE_HASH, GHW_HASH, HIERARCHY_HASH, TIMED_HASH, ARGV)
    assert result.reason is None
    candidate = result.candidate
    assert candidate is not None
    expected = row[4 if time_ps == 5000 else 5]
    assert (candidate.bits, candidate.time_ticks, candidate.time_ps,
            candidate.phase, candidate.phase_verified, candidate.element_ids) == (
                expected, time_ps, time_ps, "settled-at-timestamp", True,
                binding.waveform_element_ids)
    selected = select_observation(request, binding, (candidate,))
    assert (selected.selected_source, selected.bits, selected.known_mask) == (
        "waveform", expected, "00000000" if row[0] == "sentinel" else "11111111")
    readonly = select_observation(replace(request, phase="ReadOnly"), binding, (candidate,))
    assert readonly.selected_source == "unresolved"
    assert readonly.rejected[0].reason == "phase_mismatch"


def test_zero_tick_sections_are_ambiguous(listings):
    request, binding = row_case(time_ps=0)
    assert parse_listings(*listings, request, binding, ARGV).reason == "duplicate_requested_time"


@pytest.mark.parametrize("time_ps,bits", ((5000, "00000000"), (15000, "10100011")))
def test_existing_source_bound_input_port_uses_shared_ghw_ids(tmp_path, time_ps, bits):
    source_file = tmp_path / "parity_core.vhd"
    source_file.write_bytes(source_bytes())
    request = Request("u_core.data_in", SOURCE_HASH, time_ps,
                      "settled-at-timestamp", None, 8)
    binding = Binding(request.logical_path, SOURCE_HASH, None, 8,
                      "processorci_top.u_core.data_in",
                      "/processorci_top/u_core/data_in",
                      tuple(f"#{i}" for i in range(3, 11)), True)
    read = read_observation(request, binding, source_file, GHW_FILE,
                            SOURCE_HASH, GHW_HASH, HIERARCHY_HASH, TIMED_HASH, ARGV)
    assert read.reason is None and read.candidate is not None
    assert read.candidate.bits == bits
    assert select_observation(request, binding, (read.candidate,)).bits == bits


def test_array_index_must_match_source_binding(listings):
    request, binding = row_case(ROWS[1])
    assert parse_listings(*listings, request,
                          replace(binding, live_path="processorci_top.u_core.words[1]"),
                          ARGV).reason == "index_mismatch"
    assert parse_listings(*listings, request,
                          replace(binding, waveform_element_ids=tuple(f"#{i}" for i in range(35, 43))),
                          ARGV).reason == "identifier_mismatch"


@pytest.mark.parametrize("argv,reason", (
    (("/usr/bin/ghdl", "-r", "processorci_top", "--wave=trace.ghw"), "time_unit_absent"),
    (ARGV + ("--time-resolution=fs",), "time_unit_conflict"),
    (("/usr/bin/ghdl", "-r", "--time-resolution=fs", "--wave=trace.ghw"), "time_unit_conflict"),
    (("/usr/bin/ghdl", "-a", "--time-resolution=ps"), "invalid_run_argv"),
    (("/usr/bin/ghdl", "-r", "--time-resolution=ps"), "invalid_run_argv"),
    (ARGV + ("--wave=other.ghw",), "invalid_run_argv"),
))
def test_time_provenance(listings, argv, reason):
    request, binding = row_case()
    assert parse_listings(*listings, request, binding, argv).reason == reason


@pytest.mark.parametrize("which,old,new,reason", (
    (0, "signal /processorci_top/u_core/internal_word:",
     "signal /processorci_top/u_core/renamed:", "missing_path"),
    (0, "signal /processorci_top/u_core/internal_word: std_ulogic_vector (7 downto 0): #19-#26\n",
     "signal /processorci_top/u_core/internal_word: std_ulogic_vector (7 downto 0): #19-#26\n" * 2, "duplicate_path"),
    (0, "subtype word_array is word_array (0 to 1);",
     "subtype word_array is word_array (1 to 2);", "type_or_range_mismatch"),
    (0, "std_ulogic_vector (7 downto 0): #19-#26",
     "std_ulogic_vector (7 downto 0): #19-#25", "element_span_mismatch"),
    (0, "std_ulogic_vector (7 downto 0): #19-#26",
     "std_ulogic_vector (0 to 7): #19-#26", "malformed_hierarchy"),
    (0, "std_ulogic_vector (7 downto 0): #19-#26",
     "std_ulogic_vector (7 downto 0): #20-#27", "identifier_mismatch"),
    (0, "signal /processorci_top/u_core/internal_word: std_ulogic_vector (7 downto 0):",
     "signal /processorci_top/u_core/internal_word: word_array:", "signal_type_mismatch"),
    (1, "#19: '0' (2)\n", "", "missing_value"),
    (1, "#19: '0' (2)\n", "#19: '0' (2)\n#19: '0' (2)\n", "duplicate_selected_id"),
    (1, "#19: '0' (2)", "#19: 'Q' (2)", "malformed_value"),
    (1, "#19: '0' (2)", "#19: '0' (3)", "malformed_logic_state"),
))
def test_negative_listings(listings, which, old, new, reason):
    request, binding = row_case()
    changed = list(listings)
    text = changed[which].decode()
    assert old in text
    # Value mutations target the requested 5000 ps section, not time zero.
    if which == 1 and old.startswith("#19:"):
        before, after = text.split("Time is 5000 fs\n", 1)
        section, rest = after.split("Time is 10000 fs\n", 1)
        text = before + "Time is 5000 fs\n" + section.replace(old, new, 1) + "Time is 10000 fs\n" + rest
    else:
        text = text.replace(old, new, 1)
    changed[which] = text.encode()
    if which == 0 and (old.startswith("std_ulogic_vector (7 downto 0): #19-")
                       or old.startswith("signal /processorci_top/u_core/internal_word: std_ulogic_vector")):
        changed[1] = listings[1].replace(old.encode(), new.encode(), 1)
    assert parse_listings(*changed, request, binding, ARGV).reason == reason


def test_duplicate_requested_section_and_truncation(listings):
    request, binding = row_case()
    hierarchy, timed = listings
    text = timed.decode()
    section = text.split("Time is 5000 fs\n", 1)[1].split("Time is 10000 fs\n", 1)[0]
    duplicate = text + "Time is 15000 fs\n" + section
    assert parse_listings(hierarchy, duplicate.encode(), replace(request, time_ps=15000), binding, ARGV).reason == "duplicate_requested_time"
    assert parse_listings(hierarchy, timed[:-1], request, binding, ARGV).reason == "truncated_output"
    assert parse_listings(hierarchy, timed.replace(b"Time is 5000 fs", b"Time is 6000 fs"),
                          request, binding, ARGV).reason == "missing_time"


def test_digest_and_size_failures(tmp_path, listings, monkeypatch):
    source = tmp_path / "core.vhd"
    source.write_bytes(source_bytes())
    request, binding = row_case()
    def read(source_hash=SOURCE_HASH, ghw_hash=GHW_HASH, hierarchy_hash=HIERARCHY_HASH,
             timed_hash=TIMED_HASH, ghw=GHW_FILE):
        return read_observation(request, binding, source, ghw, source_hash,
                                ghw_hash, hierarchy_hash, timed_hash, ARGV).reason
    assert read(source_hash="0" * 64) == "invalid_pin"
    source.write_bytes(b"wrong source")
    assert read() == "source_hash_mismatch"
    source.write_bytes(source_bytes())
    wrong_ghw = tmp_path / "wrong.ghw"
    wrong_ghw.write_bytes(b"wrong trace")
    assert read(ghw=wrong_ghw) == "ghw_hash_mismatch"
    assert read(hierarchy_hash="0" * 64) == "hierarchy_hash_mismatch"
    assert read(timed_hash="0" * 64) == "timed_hash_mismatch"
    wrong_ghw.write_bytes(b"x" * (MAX_GHW + 1))
    assert read(ghw=wrong_ghw) == "input_size_limit"
    monkeypatch.setattr("src.ghw_observation_reader.MAX_HIERARCHY", 100)
    assert read() == "output_size_limit"


def test_converter_failure_and_timeout(tmp_path, monkeypatch):
    source = tmp_path / "core.vhd"
    source.write_bytes(source_bytes())
    request, binding = row_case()
    def read():
        return read_observation(request, binding, source, GHW_FILE, SOURCE_HASH,
                                GHW_HASH, HIERARCHY_HASH, TIMED_HASH, ARGV).reason
    def failed(*args, **kwargs):
        return subprocess.CompletedProcess(args, 2)
    monkeypatch.setattr("src.ghw_observation_reader.subprocess.run", failed)
    assert read() == "converter_failed"
    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired(args, 5)
    monkeypatch.setattr("src.ghw_observation_reader.subprocess.run", timeout)
    assert read() == "converter_timeout"
