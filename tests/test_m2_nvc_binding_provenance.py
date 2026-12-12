"""Source-only bindings for the pinned NVC live and FST fixture."""

import ast
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import resource
import subprocess
import tempfile

import pytest

from src.observation_contract import Binding


ROOT = Path(__file__).resolve().parents[1]
PARITY = ROOT / "tests/test_m2_cross_format_parity.py"
EXCERPT = ROOT / "tests/fixtures/m2_nvc_live_excerpt.json"
TRACE = ROOT / "tests/fixtures/m2_parity_nvc_live.fst"
CONVERTER = Path("/usr/bin/fst2vcd")
SOURCE_PIN = "34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0"
WRAPPER_PIN = "f6e9da8e0522937d504606e5273360d8b85b9ba11d5c7e6fee5608533fb15284"
CONFIG_PIN = "8f5ac0230bcca793d2b7994a1f2220bc762e1006178cb930ded0c6864d2e154a"
REPORT_PIN = "b79dc2956c1240110b2357f82bd2a1456348a6550aefb66ff11df922a7f3dbb2"
EXCERPT_PIN = "1a6480e75c4445e38f0fba01e9a89b0c5fb59e5187d012ff5440dfc2a184bdc3"
TRACE_PIN = "7f224614b67459ef52e18b42320362bb01c387c0a29e13cfaeb0010ceaa9f1ca"
CONVERTER_PIN = "727e1d46c9e0163a2e9fe393dfaab5b73f13915d98d433ffbfc3456ba678c622"
VCD_PIN = "a9b48640aa7ade225f5132f5cc0e730957cd94d13032976f53b9f58ef6cbfd7b"
SELECTED = {"internal_word": "&", "words[0]": "'", "words[1]": "(", "sentinel": ")"}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def literals():
    found = {}
    for node in ast.parse(PARITY.read_text()).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in {"VHDL_CORE", "VHDL_WRAPPER"}:
                assert name not in found
                found[name] = ast.literal_eval(node.value).encode()
    assert set(found) == {"VHDL_CORE", "VHDL_WRAPPER"}
    return found["VHDL_CORE"], found["VHDL_WRAPPER"]


def source_ok(core, wrapper):
    if (digest(core), digest(wrapper)) != (SOURCE_PIN, WRAPPER_PIN):
        return False
    core_text, wrapper_text = core.decode(), wrapper.decode()
    core_clauses = (
        r"entity\s+parity_core\s+is",
        r"type\s+word_array\s+is\s+array\s*\(\s*0\s+to\s+1\s*\)\s+of\s+std_logic_vector\s*\(\s*7\s+downto\s+0\s*\)\s*;",
        r"signal\s+internal_word\s*:\s*std_logic_vector\s*\(\s*7\s+downto\s+0\s*\)\s*;",
        r"signal\s+words\s*:\s*word_array\s*;",
        r"signal\s+sentinel\s*:\s*std_logic_vector\s*\(\s*7\s+downto\s+0\s*\)\s*;",
    )
    wrapper_clauses = (
        r"entity\s+processorci_top\s+is",
        r"u_core\s*:\s*entity\s+work\.parity_core\s+port\s+map\s*\(\s*clk\s*=>\s*sys_clk\s*,\s*rst\s*=>\s*sys_rst\s*,\s*data_in\s*=>\s*data_in\s*,\s*data_out\s*=>\s*data_out\s*\)\s*;",
    )
    return (all(len(re.findall(pattern, core_text, re.I)) == 1 for pattern in core_clauses)
            and all(len(re.findall(pattern, wrapper_text, re.I)) == 1 for pattern in wrapper_clauses)
            and len(re.findall(r"\bentity\s+work\.parity_core\b", wrapper_text, re.I)) == 1)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate excerpt key: {key}")
        result[key] = value
    return result


def load_excerpt(data):
    return json.loads(data, object_pairs_hook=unique_object)


def excerpt_ok(run):
    if (not isinstance(run, dict) or set(run) != {"schema", "checkpoint_revision", "report_sha256", "source_sha256", "wrapper_sha256", "config_sha256", "trace", "live"}
            or tuple(run[k] for k in ("schema", "checkpoint_revision", "report_sha256", "source_sha256", "wrapper_sha256", "config_sha256"))
            != ("m2-nvc-binding-live-excerpt-v1", "44f28fe", REPORT_PIN, SOURCE_PIN, WRAPPER_PIN, CONFIG_PIN)
            or run["trace"] != {"bytes": 498, "sha256": TRACE_PIN}
            or not isinstance(run["live"], list) or len(run["live"]) != 2):
        return False
    for time, row in zip((5000, 15000), run["live"]):
        if (not isinstance(row, dict) or set(row) != {"time_ps", "phase", "core_path", "fields"}
                or type(row["time_ps"]) is not int or row["time_ps"] != time
                or row["phase"] != "ReadOnly" or row["core_path"] != "processorci_top.u_core"
                or not isinstance(row["fields"], dict) or set(row["fields"]) != set(SELECTED)):
            return False
        for field, item in row["fields"].items():
            bounds = [0, 1] if field.startswith("words[") else None
            if (not isinstance(item, dict) or set(item) != {"path", "array_indices", "width", "status"}
                    or item["path"] != f"processorci_top.u_core.{field}"
                    or item["array_indices"] != bounds
                    or (bounds is not None and (not isinstance(item["array_indices"], list)
                                               or any(type(index) is not int for index in item["array_indices"])))
                    or type(item["width"]) is not int
                    or item["width"] != 8 or item["status"] != "visible with exact bits"):
                return False
    return True


def parse_declarations(data):
    text = data.decode("ascii")
    scales = re.findall(r"\$timescale\s+(\d+)\s*(fs|ps|ns)\s+\$end", text)
    if scales != [("1", "fs")]:
        return None
    scope, declarations, scopes = [], [], []
    for line in text.splitlines():
        parts = line.strip().split()
        if not parts:
            continue
        if parts[0] == "$scope":
            if len(parts) != 4 or parts[-1] != "$end":
                return None
            scope.append(parts[2])
            scopes.append((tuple(scope), parts[1]))
        elif parts[0] == "$upscope":
            if parts != ["$upscope", "$end"] or not scope:
                return None
            scope.pop()
        elif parts[0] == "$var":
            if len(parts) != 6 or parts[-1] != "$end" or not parts[2].isdigit():
                return None
            declarations.append((".".join((*scope, parts[4])), parts[3], int(parts[2])))
    if scope or scopes != [(('processorci_top',), 'vhdl_architecture'),
                           (('processorci_top', 'u_core'), 'vhdl_architecture')]:
        return None
    return declarations


def trace_ok(declarations):
    if declarations is None:
        return False
    selected_ids = []
    for field, ident in SELECTED.items():
        path = f"processorci_top.u_core.{field}[7:0]"
        if [d for d in declarations if d[0] == path] != [(path, ident, 8)]:
            return False
        selected_ids.append(ident)
        if field.startswith("words[") and int(field[6]) not in range(0, 2):
            return False
    return len(set(selected_ids)) == len(selected_ids)


def bind(field, time, core, wrapper, run, declarations):
    if (field not in SELECTED or time not in (5000, 15000) or not source_ok(core, wrapper)
            or not excerpt_ok(run) or not trace_ok(declarations)):
        return None
    index = int(field[6]) if field.startswith("words[") else None
    logical = f"u_core.{field}"
    return Binding(logical, SOURCE_PIN, index, 8, f"processorci_top.{logical}",
                   f"processorci_top.u_core.{field}[7:0]", (SELECTED[field],), True)


@pytest.fixture(scope="module")
def evidence():
    core, wrapper = literals()
    raw = EXCERPT.read_bytes()
    assert (len(raw), digest(raw)) == (2502, EXCERPT_PIN), "excerpt pin changed"
    run = load_excerpt(raw)
    assert source_ok(core, wrapper) and excerpt_ok(run), "source or excerpt pin changed"
    return core, wrapper, run


@pytest.fixture(scope="module")
def declarations():
    raw = TRACE.read_bytes()
    assert (len(raw), digest(raw)) == (498, TRACE_PIN), "trace pin changed"
    assert digest(CONVERTER.read_bytes()) == CONVERTER_PIN, "converter pin changed"
    with tempfile.TemporaryFile() as out:
        def cap_output():
            resource.setrlimit(resource.RLIMIT_FSIZE, (16 * 1024, 16 * 1024))
        proc = subprocess.run((str(CONVERTER), str(TRACE)), stdout=out, stderr=subprocess.PIPE,
                              timeout=5, preexec_fn=cap_output, check=False)
        assert proc.returncode == 0 and out.tell() <= 16 * 1024, "bounded conversion failed"
        out.seek(0)
        vcd = out.read(16 * 1024 + 1)
    assert (len(vcd), digest(vcd)) == (877, VCD_PIN), "converted VCD pin changed"
    result = parse_declarations(vcd)
    assert trace_ok(result), "selected VCD declarations changed"
    return result


@pytest.mark.parametrize("time", (5000, 15000))
@pytest.mark.parametrize("field", tuple(SELECTED))
def test_pinned_fixture_binding(evidence, declarations, field, time):
    binding = bind(field, time, *evidence, declarations)
    assert binding is not None and binding.source_verified
    assert binding.waveform_element_ids == (SELECTED[field],)


@pytest.mark.parametrize("target", ("core", "wrapper", "declaration", "instance"))
def test_changed_source_leaves_no_binding(evidence, declarations, target):
    core, wrapper, run = evidence
    if target == "core":
        core += b" "
    elif target == "wrapper":
        wrapper += b" "
    elif target == "declaration":
        core = core.replace(b"signal sentinel : std_logic_vector(7 downto 0)", b"signal sentinel : std_logic_vector(6 downto 0)")
    else:
        wrapper = wrapper.replace(b"data_out => data_out", b"data_out => data_in")
    assert bind("sentinel", 5000, core, wrapper, run, declarations) is None


@pytest.mark.parametrize("change", ("schema", "revision", "report", "source", "wrapper", "config", "trace", "time", "phase", "core_path", "missing", "extra", "path", "index", "width", "status"))
def test_changed_excerpt_leaves_no_binding(evidence, declarations, change):
    core, wrapper, original = evidence
    run = deepcopy(original)
    row = run["live"][0]
    item = row["fields"]["words[0]"]
    if change in {"schema", "revision", "report", "source", "wrapper", "config"}:
        key = {"revision": "checkpoint_revision", "report": "report_sha256", "source": "source_sha256", "wrapper": "wrapper_sha256", "config": "config_sha256"}.get(change, change)
        run[key] = "changed"
    elif change == "trace":
        run["trace"]["sha256"] = "changed"
    elif change in {"time", "phase", "core_path"}:
        row[{"time": "time_ps"}.get(change, change)] = "changed"
    elif change == "missing":
        del row["fields"]["sentinel"]
    elif change == "extra":
        row["fields"]["other"] = deepcopy(item)
    else:
        item[{"index": "array_indices"}.get(change, change)] = {"path": "processorci_top.u_core.words[1]", "index": [1, 0], "width": 7, "status": "missing"}[change]
    assert bind("words[0]", 5000, core, wrapper, run, declarations) is None


@pytest.mark.parametrize("change", ("path", "id", "width", "duplicate_path", "duplicate_id", "scope"))
def test_changed_trace_leaves_no_binding(evidence, declarations, change):
    rows = deepcopy(declarations)
    selected = ("processorci_top.u_core.words[0][7:0]", "'", 8)
    pos = rows.index(selected)
    if change == "duplicate_path":
        rows.append(selected)
    elif change == "duplicate_id":
        rows[rows.index(("processorci_top.u_core.words[1][7:0]", "(", 8))] = ("processorci_top.u_core.words[1][7:0]", "'", 8)
    else:
        rows[pos] = {"path": ("processorci_top.u_core.words[1][7:0]", "'", 8),
                     "id": (selected[0], "?", 8), "width": (selected[0], "'", 7),
                     "scope": ("processorci_top.other.words[0][7:0]", "'", 8)}[change]
    assert bind("words[0]", 5000, *evidence, rows) is None


def test_duplicate_json_key_rejected():
    with pytest.raises(ValueError, match="duplicate excerpt key"):
        load_excerpt('{"fields":{"words[0]":{},"words[0]":{}}}')


def test_nonfixture_request_leaves_no_binding(evidence, declarations):
    assert bind("words[2]", 5000, *evidence, declarations) is None
    assert bind("words[0]", 5001, *evidence, declarations) is None


def test_unrelated_input_may_share_selected_id():
    rows = [(f"processorci_top.u_core.{field}[7:0]", ident, 8)
            for field, ident in SELECTED.items()]
    assert trace_ok(rows + [("processorci_top.u_core.data_in[7:0]", "&", 8)])
