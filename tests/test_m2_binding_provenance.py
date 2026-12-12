"""Fixture-only source, live-handle, and trace-declaration binding evidence."""

import ast
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess

import pytest

from src.fst_observation_reader import CONVERTER as FST_CONVERTER, CONVERTER_SHA256 as FST_CONVERTER_HASH, parse_vcd
from src.ghw_observation_reader import CONVERTER as GHW_CONVERTER, CONVERTER_SHA256 as GHW_CONVERTER_HASH, parse_listings
from src.observation_contract import Binding, Request

ROOT = Path(__file__).resolve().parents[1]
EXCERPT = ROOT / "tests/fixtures/m2_binding_live_excerpt.json"
PARITY = ROOT / "tests/test_m2_cross_format_parity.py"
PINS = {
    "verilator": ("SV_CORE", "c5ae5537ca8eebc339b1058ccc6719a87efe3c02a5c64b3d386e3b2fbd510baf",
                  "SV_WRAPPER", "942c262e5d7090213f904edc7d6336669886969f3c1b62fb8cd7490a76cdc827",
                  "150f3c945a6b3bcaeecdba1bd842ec31956128e2f683cd07f9ce30981977e308", 679,
                  "1da5fda05b2fac7d5ba8a82d7ec6dafcb531a3af84a18f80effcb3901d113fbf", "9f5bbb2"),
    "ghdl": ("VHDL_CORE", "34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0",
             "VHDL_WRAPPER", "f6e9da8e0522937d504606e5273360d8b85b9ba11d5c7e6fee5608533fb15284",
             "de5e1f1ab1fb901080288b4822ccc0eac97b43312861045d95dc531e19319427", 803,
             "9f078744cff7f09e30b00bc6c495e2bdf8e27006f77d67c46fe41d356ec4d19a", "894ada8"),
}
FIELDS = {"verilator": ("internal_word", "words[0]", "words[1]"),
          "ghdl": ("internal_word", "words[0]", "words[1]", "sentinel")}
FST_IDS = {"internal_word": "-", "words[0]": ".", "words[1]": "/"}
GHW_START = {"internal_word": 19, "words[0]": 27, "words[1]": 35, "sentinel": 43}
GHW_ARGV = ("/usr/bin/ghdl", "-r", "--time-resolution=ps", "processorci_top", "--wave=trace.ghw")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate excerpt key: {key}")
        result[key] = value
    return result


def load_excerpt(data):
    return json.loads(data, object_pairs_hook=unique_object)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def literals():
    tree = ast.parse(PARITY.read_text())
    names = {"SV_CORE", "SV_WRAPPER", "VHDL_CORE", "VHDL_WRAPPER"}
    found = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in names:
                assert name not in found
                found[name] = ast.literal_eval(node.value).encode()
    assert set(found) == names
    return found


def source_ok(frontend, core, wrapper):
    _, core_pin, _, wrapper_pin, *_ = PINS[frontend]
    if digest(core) != core_pin or digest(wrapper) != wrapper_pin:
        return False
    if frontend == "verilator":
        clauses = (b"module parity_core(", b"logic [7:0] internal_word;",
                   b"logic [7:0] words [0:1];")
        wrapper_clauses = (b"module processorci_top(",
                           b"parity_core u_core (.clk(sys_clk), .rst(sys_rst),",
                           b".data_in(data_in), .data_out(data_out));")
    else:
        clauses = (b"entity parity_core is", b"type word_array is array (0 to 1) of std_logic_vector(7 downto 0);",
                   b"signal internal_word : std_logic_vector(7 downto 0);",
                   b"signal words : word_array;", b"signal sentinel : std_logic_vector(7 downto 0);")
        wrapper_clauses = (b"entity processorci_top is", b"u_core : entity work.parity_core",
                           b"port map (clk => sys_clk, rst => sys_rst,",
                           b"data_in => data_in, data_out => data_out);")
    return all(core.count(x) == 1 for x in clauses) and all(wrapper.count(x) == 1 for x in wrapper_clauses)


def trace_path(frontend, field):
    stem = "processorci_top.u_core" if frontend == "verilator" else "/processorci_top/u_core"
    if frontend == "verilator":
        return f"{stem}.words.words{field[5:]}" if field.startswith("words[") else f"{stem}.{field}"
    return f"{stem}/words" if field.startswith("words[") else f"{stem}/{field}"


def trace_ids(frontend, field):
    return ((FST_IDS[field],) if frontend == "verilator" else
            tuple(f"#{n}" for n in range(GHW_START[field], GHW_START[field] + 8)))


def bind(frontend, run, field, core, wrapper, *, path=None, ids=None):
    """Return no binding unless every fixed fixture provenance fact matches."""
    if frontend not in PINS or field not in FIELDS[frontend] or not source_ok(frontend, core, wrapper):
        return None
    _, core_pin, _, wrapper_pin, trace_pin, trace_size, report_pin, revision = PINS[frontend]
    if (set(run) != {"checkpoint_revision", "report_sha256", "source_sha256", "wrapper_sha256", "trace", "live"}
            or (run["checkpoint_revision"], run["report_sha256"], run["source_sha256"], run["wrapper_sha256"])
            != (revision, report_pin, core_pin, wrapper_pin)
            or run["trace"] != {"bytes": trace_size, "sha256": trace_pin}
            or len(run["live"]) != 2):
        return None
    logical = f"u_core.{field}"
    live_path = f"processorci_top.{logical}"
    index = int(field[6]) if field.startswith("words[") else None
    expected_keys = (set(("path", "index", "indices", "declared_width", "bit_count", "status"))
                     if frontend == "verilator" else set(("path", "indices", "width", "status")))
    for time, record in zip((5000, 15000), run["live"]):
        if (set(record) != {"time_ps", "core_path", "fields"} or record["time_ps"] != time
                or record["core_path"] != "processorci_top.u_core"
                or set(record["fields"]) != set(FIELDS[frontend])):
            return None
        for name, item in record["fields"].items():
            item_index = int(name[6]) if name.startswith("words[") else None
            if (set(item) != expected_keys or item["path"] != f"processorci_top.u_core.{name}"
                    or item["indices"] != ([0, 1] if item_index is not None else None)
                    or item["status"] != "visible with exact bits"):
                return None
            if frontend == "verilator":
                if item["index"] != item_index or item["declared_width"] != 8 or item["bit_count"] != 8:
                    return None
            elif item["width"] != 8:
                return None
    expected_path, expected_ids = trace_path(frontend, field), trace_ids(frontend, field)
    if path is not None and path != expected_path or ids is not None and ids != expected_ids:
        return None
    return Binding(logical, core_pin, index, 8, live_path, expected_path, expected_ids, True)


@pytest.fixture(scope="module")
def evidence():
    raw = load_excerpt(EXCERPT.read_text())
    assert set(raw) == {"schema", "runs"} and raw["schema"] == "m2-binding-live-excerpt-v1"
    assert set(raw["runs"]) == set(PINS)
    return raw["runs"], literals()


@pytest.fixture(scope="module")
def decoded():
    traces = {}
    for frontend, name, converter, converter_hash, flags, hashes in (
        ("verilator", "m2_parity_verilator.fst", FST_CONVERTER, FST_CONVERTER_HASH, (),
         ((1077, "0e8a436ffba406b279978ebd20380c2cc3cd6a825d91f117cc99c33bb8b28680"),)),
        ("ghdl", "m2_parity_ghdl.ghw", GHW_CONVERTER, GHW_CONVERTER_HASH, (("-H", "-t"), ("-H", "-T", "-s")),
         ((1393, "2896055913ab5fa17a7fc5c76701343827892f56814056b6497f96d4e4f642bf"),
          (4224, "5caa587de1b3d873aa02d160bde8de46b858ed64e4cacbb36211052f172825a1")))):
        path = ROOT / "tests/fixtures" / name
        assert (path.stat().st_size, digest(path.read_bytes())) == (PINS[frontend][5], PINS[frontend][4])
        assert digest(converter.read_bytes()) == converter_hash
        if frontend == "verilator":
            data = (subprocess.check_output((str(converter), str(path)), timeout=5),)
        else:
            data = tuple(subprocess.check_output((str(converter), *flag, str(path)), timeout=5) for flag in flags)
        assert tuple((len(x), digest(x)) for x in data) == hashes
        traces[frontend] = data
    return traces


@pytest.mark.parametrize("frontend", ("verilator", "ghdl"))
@pytest.mark.parametrize("time", (5000, 15000))
def test_pinned_source_live_and_decoded_trace_bindings(evidence, decoded, frontend, time):
    runs, source = evidence
    core_name, _, wrapper_name, *_ = PINS[frontend]
    core, wrapper = source[core_name], source[wrapper_name]
    for field in FIELDS[frontend]:
        binding = bind(frontend, runs[frontend], field, core, wrapper)
        assert binding is not None and binding.source_verified
        request = Request(binding.logical_path, binding.source_digest, time,
                          "settled-at-timestamp", binding.index, 8)
        if frontend == "verilator":
            result = parse_vcd(decoded[frontend][0], request, binding)
        else:
            result = parse_listings(*decoded[frontend], request, binding, GHW_ARGV)
        assert result.reason is None and result.candidate is not None
        assert result.candidate.observed_path == binding.waveform_path
        assert result.candidate.element_ids == binding.waveform_element_ids
        assert result.candidate.time_ps == time


@pytest.mark.parametrize("frontend", ("verilator", "ghdl"))
def test_source_and_wrapper_mutations_leave_no_binding(evidence, frontend):
    runs, source = evidence
    core_name, _, wrapper_name, *_ = PINS[frontend]
    core, wrapper = source[core_name], source[wrapper_name]
    assert bind(frontend, runs[frontend], "internal_word", core + b" ", wrapper) is None
    assert bind(frontend, runs[frontend], "internal_word", core, wrapper + b" ") is None
    assert bind(frontend, runs[frontend], "internal_word", core,
                wrapper.replace(b"u_core", b"other_", 1)) is None


@pytest.mark.parametrize("frontend", ("verilator", "ghdl"))
@pytest.mark.parametrize("change", ("swapped_indices", "live_path", "live_width", "duplicate_field", "missing_field", "wrong_trace_path", "wrong_trace_id"))
def test_inconsistent_evidence_leaves_no_binding(evidence, frontend, change):
    runs, source = evidence
    core_name, _, wrapper_name, *_ = PINS[frontend]
    run = deepcopy(runs[frontend])
    field = "words[0]"
    kwargs = {}
    if change == "swapped_indices":
        for record in run["live"]:
            if frontend == "verilator":
                record["fields"][field]["index"] = 1
            else:
                record["fields"][field]["indices"] = [1, 0]
    elif change == "live_path":
        run["live"][0]["fields"][field]["path"] = "processorci_top.u_core.words[1]"
    elif change == "live_width":
        key = "declared_width" if frontend == "verilator" else "width"
        run["live"][0]["fields"][field][key] = 7
    elif change == "duplicate_field":
        run["live"][0]["fields"]["words[0] duplicate"] = deepcopy(run["live"][0]["fields"][field])
    elif change == "missing_field":
        del run["live"][0]["fields"][field]
    elif change == "wrong_trace_path":
        kwargs["path"] = trace_path(frontend, "words[1]" if frontend == "verilator" else "sentinel")
    else:
        kwargs["ids"] = trace_ids(frontend, "words[1]")
    assert bind(frontend, run, field, source[core_name], source[wrapper_name], **kwargs) is None


def test_duplicate_json_key_is_rejected():
    with pytest.raises(ValueError, match="duplicate excerpt key"):
        load_excerpt('{"fields":{"words[0]":{},"words[0]":{}}}')
