"""Clocked-reset PicoRV32 observation and saved-artifact controls."""
import copy
import hashlib
import json
import os
import re
from pathlib import Path

import pytest

EXPECTED = "processorci_top.Processor.mem_addr"
TOP = "processorci_top.core_addr"
INSTR = "processorci_top.Processor.mem_instr"
CORE_HEAD = "87c89acc18994c8cf9a2311e871818e87d304568"
PINS = {
    "published_config": ("/home/gabcro/Code/Processor_CI/RV-Bench/config/cores/picorv32.json", "5d1ebde8a445dccafb619c42a8c10780b9bbcf96d79c13728da13091216d50d1"),
    "core_top": ("/home/gabcro/Code/Processor_CI/RV-Bench/cores/picorv32/picorv32.v", "0836050971b3c6cdd28ac3b1e5719a67fb645161912bef1e472e63995ceb0622"),
    "wrapper": ("/home/gabcro/Code/Processor_CI/wrappers/picorv32.sv", "a65ce8b18ab0bfc84589ae9e6f52f7678566c2d45f6c423ca89ef5dc3f8d8bae"),
    "verilator": ("/usr/bin/verilator", "d74a5f9cbe9665135fcdcfe2415894e26951d98eb5f01621c38955e6845003d9"),
    "fst2vcd": ("/usr/bin/fst2vcd", "727e1d46c9e0163a2e9fe393dfaab5b73f13915d98d433ffbfc3456ba678c622"),
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def mask(bits):
    return "".join("1" if c in "01" else "0" for c in bits)


def parse_vcd(path):
    """Read all declarations and every selected value event, in physical ps."""
    scope, declarations, events = [], [], []
    scale = tick = None
    header = True
    selected_id = None
    for raw in Path(path).read_text(encoding="ascii").splitlines():
        line = raw.strip()
        if header:
            if line.startswith("$timescale"):
                line = line.removeprefix("$timescale").removesuffix("$end").strip()
            match = re.fullmatch(r"(\d+)\s*(s|ms|us|ns|ps)", line)
            if match and scale is None:
                scale = int(match[1]) * {"s": 10**12, "ms": 10**9, "us": 10**6, "ns": 10**3, "ps": 1}[match[2]]
            elif line.startswith("$scope "):
                scope.append(line.split()[2])
            elif line == "$upscope $end":
                scope.pop()
            elif line.startswith("$var "):
                parts = line.split()
                declarations.append({"path": ".".join((*scope, parts[4])), "width": int(parts[2]),
                                     "id": parts[3], "range": parts[5] if len(parts) > 6 else ""})
            elif line == "$enddefinitions $end":
                header = False
                matches = [d for d in declarations if d["path"] == EXPECTED]
                if len(matches) != 1:
                    raise ValueError("internal declaration count")
                selected_id = matches[0]["id"]
        elif line.startswith("#"):
            tick = int(line[1:])
        elif line.startswith("b"):
            parts = line.split()
            if len(parts) == 2 and parts[1] == selected_id:
                bits = parts[0][1:].lower().zfill(32)
                if tick is None or len(bits) != 32 or any(c not in "01xz" for c in bits):
                    raise ValueError("event width or value")
                events.append({"time_ps": tick * scale, "id": selected_id, "bits": bits, "known_mask": mask(bits)})
    if header or scale is None or tick is None or not events:
        raise ValueError("incomplete VCD")
    return declarations, events, scale, tick * scale


def admit(f, wrapper, declarations, events):
    """Admit only a fully pinned, two-fetch, phase-labelled binding."""
    try:
        root = Path(f["scratch_root"])
        if f["source_head"] != CORE_HEAD:
            return False
        for key, (path, expected) in PINS.items():
            if f["pins"][key] != expected or sha(path) != expected:
                return False
        for name, meta in f["artifacts"].items():
            path = root / name
            if not path.is_file() or sha(path) != meta["sha256"] or path.stat().st_size != meta["size"]:
                return False
        raw = [json.loads(line) for line in (root / "live.jsonl").read_text().splitlines()]
        if f["reset_edges"] != [x for x in raw if x["kind"] == "reset_edge"]:
            return False
        if f["accepted_fetches"] != [x for x in raw if x["kind"] == "accepted_fetch"]:
            return False
        if f["live"] != [x for x in raw if x["kind"] == "live"]:
            return False
        releases = [x for x in raw if x["kind"] == "reset_release"]
        if len(releases) != 1 or f["reset_release_time_ps"] != releases[0]["time_ps"]:
            return False
        if f["pins"]["cocotb_version"] != "2.1.0" or f["pins"]["verilator_version"] != "5.054":
            return False
        if f["pins"]["config_sim_files"] is not None or f["pins"]["define"] != "SIMULATION":
            return False
        if len(re.findall(r"\bpicorv32\s+Processor\s*\(", wrapper)) != 1:
            return False
        for port, wire in (("mem_addr", "core_addr"), ("mem_valid", "core_stb"),
                           ("mem_ready", "_core_ack"), ("mem_rdata", "_core_data_in")):
            if len(re.findall(r"\." + port + r"\s*\(\s*" + wire + r"\s*\)", wrapper)) != 1:
                return False
        if len(re.findall(r"\.mem_instr\s*\(\s*\)", wrapper)) != 1:
            return False
        argv_rows = [json.loads(x) for x in (root / "frontend_argv.jsonl").read_text().splitlines()]
        compiles = [x for x in argv_rows if "-cc" in x]
        if len(compiles) != 1 or compiles[0] != f["compile_argv"]:
            return False
        argv = compiles[0]
        sources = [PINS["core_top"][0], *[f"/home/gabcro/Code/Processor_CI/wrappers/internal/{x}.sv" for x in
                   ("ahblite_to_wishbone", "axi4lite_to_wishbone", "axi4_to_wishbone")], PINS["wrapper"][0]]
        if [x for x in argv if x.startswith("/") and x.endswith((".v", ".sv"))] != sources:
            return False
        if [x for x in argv if x.startswith("-D")] != ["-DSIMULATION"]:
            return False
        if argv[argv.index("--top-module") + 1] != "processorci_top":
            return False
        if any(argv.count(x) != 1 for x in ("--vpi", "--public-flat-rw", "--trace", "--trace-structs", "--trace-underscore", "--trace-fst")):
            return False
        if f["make_argv"] != ["make", "-j1", "-f", str(root / "Makefile"), "regression", "SIM_ARGS=--trace",
                              "COCOTB_HDL_TIMEUNIT=1ns", "COCOTB_HDL_TIMEPRECISION=1ps",
                              f"COCOTB_RESULTS_FILE={root / 'cocotb.xml'}"]:
            return False
        parsed = parse_vcd(root / "dump.vcd")
        if parsed[0] != declarations or parsed[1] != events or parsed[2:] != (f["timescale_ps"], f["final_time_ps"]):
            return False
        selected = [d for d in declarations if d["path"] == EXPECTED]
        if len(selected) != 1 or selected[0]["width"] != 32 or selected[0]["range"] != "[31:0]":
            return False
        ident = selected[0]["id"]
        if sum(d["id"] == ident for d in declarations) != 1 or f["selected_declaration"] != selected[0]:
            return False
        if any(e["id"] != ident for e in events):
            return False
        if any(a["time_ps"] >= b["time_ps"] for a, b in zip(events, events[1:])):
            return False
        if f["source_verified"] is not True or f["result"]["exit_code"] != 0 or f["result"]["xml_failures"] or f["result"]["xml_errors"]:
            return False
        reset = f["reset_edges"]
        if len(reset) < 2 or any(r["rst_n"] != 0 or r["sys_clk"] != 1 for r in reset[:2]):
            return False
        if reset[0]["time_ps"] >= reset[1]["time_ps"] or f["reset_release_time_ps"] <= reset[1]["time_ps"]:
            return False
        accepted = f["accepted_fetches"]
        if len(accepted) != 2 or [x["address"] for x in accepted] != [0, 4]:
            return False
        if len({(x["cycle"], x["edge_time_ps"]) for x in accepted}) != len(accepted):
            return False
        for x in accepted:
            if (x["valid"], x["ack"], x["write"], x["select"], x["mem_instr"]) != (1, 1, 0, 0, 1):
                return False
            if not (f["reset_release_time_ps"] < x["request_time_ps"] < x["response_time_ps"] < x["sample_time_ps"] < x["edge_time_ps"] <= 10**6):
                return False
            if x["cycle"] >= 100 or x["pre_edge"]["address"] != x["address"] or x["pre_edge"]["valid"] != 1:
                return False
            if x["response_data"] != {0: 0x13, 4: 0x13, 8: 0x6f}.get(x["address"], 0):
                return False
            requests = [r for r in raw if r["kind"] == "request" and r["cycle"] == x["cycle"]]
            responses = [r for r in raw if r["kind"] == "response" and r["cycle"] == x["cycle"]]
            if (len(requests) != 1 or len(responses) != 1
                    or requests[0]["time_ps"] != x["request_time_ps"]
                    or {k: requests[0][k] for k in x["pre_edge"]} != x["pre_edge"]
                    or responses[0]["time_ps"] != x["response_time_ps"]
                    or responses[0]["ack"] != 1 or responses[0]["data"] != x["response_data"]):
                return False
        rows = f["live"]
        waves = f["waveform_checkpoints"]
        if len(rows) != 2 or len(waves) != 2:
            return False
        for row, wave, fetch in zip(rows, waves, accepted[:2]):
            if (row["phase"] != "ReadOnly" or row["path"] != EXPECTED or row["top_path"] != "processorci_top"
                    or row["instance_path"] != "processorci_top.Processor" or row["instance_count"] != 1
                    or row["width"] != 32 or row["range"] != "[31:0]" or row["core_addr_path"] != TOP
                    or row["core_addr_width"] != 32 or row["core_addr_range"] != "[31:0]"
                    or row["mem_instr_path"] != INSTR or row["mem_instr"] != 1
                    or row["time_ps"] != fetch["sample_time_ps"] or row["cycle"] != fetch["cycle"]
                    or row["bits"] != f'{fetch["address"]:032b}' or row["known_mask"] != "1" * 32
                    or row["core_addr_bits"] != row["bits"] or row["core_addr_known_mask"] != row["known_mask"]):
                return False
            prior = [e for e in events if e["time_ps"] <= row["time_ps"]]
            if not prior or wave != {"phase": "settled-at-timestamp", "time_ps": row["time_ps"],
                                     "last_event_time_ps": prior[-1]["time_ps"], "id": ident,
                                     "bits": prior[-1]["bits"], "known_mask": prior[-1]["known_mask"]}:
                return False
            if wave["bits"] != row["bits"] or wave["known_mask"] != row["known_mask"]:
                return False
        return True
    except (KeyError, ValueError, TypeError, OSError, IndexError):
        return False


def test_saved_artifact_controls():
    fixture = json.loads((Path(__file__).parent / "fixtures/m2_picorv32_clocked_reset_excerpt.json").read_text())
    wrapper = Path(PINS["wrapper"][0]).read_text()
    declarations, events, _, _ = parse_vcd(Path(fixture["scratch_root"]) / "dump.vcd")
    assert admit(fixture, wrapper, declarations, events) is fixture["source_verified"]
    if not fixture["source_verified"]:
        pytest.skip("No positive two-fetch artifact; dynamic controls specified in admit() only")
    mutations = []
    for key in PINS:
        mutations.append(lambda f, k=key: f["pins"].__setitem__(k, "0" * 64))
    for key in ("Makefile", "picorv32.json", "run_test_source.py", "dump.fst", "dump.vcd", "live.jsonl"):
        mutations.append(lambda f, k=key: f["artifacts"][k].__setitem__("sha256", "0" * 64))
    for field in ("time_ps", "rst_n", "sys_clk"):
        mutations.append(lambda f, k=field: f["reset_edges"][0].__setitem__(k, -1))
    for field, value in (("mem_instr", 0), ("ack", 0), ("address", 8), ("edge_time_ps", 0)):
        mutations.append(lambda f, k=field, v=value: f["accepted_fetches"][0].__setitem__(k, v))
    for field, value in (("path", TOP), ("width", 31), ("range", "[0:31]"), ("phase", "Normal"),
                         ("time_ps", -1), ("instance_count", 2), ("core_addr_path", "decoy")):
        mutations.append(lambda f, k=field, v=value: f["live"][0].__setitem__(k, v))
    mutations += [lambda f: f["accepted_fetches"].insert(0, copy.deepcopy(f["accepted_fetches"][0])),
                  lambda f: f["accepted_fetches"].pop(0),
                  lambda f: f["waveform_checkpoints"][0].__setitem__("bits", "1" * 32),
                  lambda f: f["compile_argv"].remove("--trace-fst")]
    for mutate in mutations:
        changed = copy.deepcopy(fixture)
        mutate(changed)
        assert not admit(changed, wrapper, declarations, events)
    bad_wrappers = [wrapper.replace("picorv32 Processor (", "picorv32 Other (")]
    for port, wire in (("mem_addr", "core_addr"), ("mem_valid", "core_stb"),
                       ("mem_ready", "_core_ack"), ("mem_rdata", "_core_data_in")):
        bad_wrappers.append(re.sub(r"\." + port + r"\s*\(\s*" + wire + r"\s*\)",
                                   f".{port}(decoy)", wrapper, count=1))
    for bad_wrapper in bad_wrappers:
        assert not admit(fixture, bad_wrapper, declarations, events)
    for changed in ([dict(d, id="wrong") if d["path"] == EXPECTED else d for d in declarations],
                    [dict(d, range="[0:31]") if d["path"] == EXPECTED else d for d in declarations],
                    [*declarations, dict(fixture["selected_declaration"], path="decoy")]):
        assert not admit(fixture, wrapper, changed, events)
    changed_events = copy.deepcopy(events)
    changed_events[-1]["bits"] = "1" * 32
    assert not admit(fixture, wrapper, declarations, changed_events)


try:
    import cocotb
    from cocotb.triggers import ReadOnly, Timer
    from cocotb.utils import get_sim_time
except ImportError:
    cocotb = None


if cocotb is not None:
    @cocotb.test()
    async def capture_clocked_reset(dut):
        log = Path(os.environ["M2_CLOCKED_RESET_LIVE_LOG"])

        def emit(**row):
            with log.open("a") as stream:
                stream.write(json.dumps(row, sort_keys=True) + "\n")

        def now():
            return int(get_sim_time(unit="ps"))

        dut.sys_clk.value = 0
        dut.rst_n.value = 0
        dut.core_ack.value = 0
        dut.core_data_in.value = 0
        # Two complete rising edges while reset is active, each followed by a falling edge.
        for number in range(2):
            await Timer(5000, unit="ps")
            dut.sys_clk.value = 1
            await Timer(1000, unit="ps")
            emit(kind="reset_edge", number=number, time_ps=now() - 1000, sys_clk=1, rst_n=int(dut.rst_n.value))
            assert int(dut.rst_n.value) == 0
            dut.sys_clk.value = 0
            await Timer(4000, unit="ps")
        dut.rst_n.value = 1
        emit(kind="reset_release", time_ps=now(), rst_n=1)
        instances = [h for h in dut if h._name == "Processor"]
        assert len(instances) == 1
        processor = instances[0]
        internal = processor._get("mem_addr")
        instr = processor._get("mem_instr")
        top = dut._get("core_addr")
        assert internal is not None and instr is not None and top is not None
        assert internal._path == EXPECTED and instr._path == INSTR and top._path == TOP
        assert len(internal) == len(top) == 32
        assert (internal.range.left, internal.range.right) == (31, 0)
        assert (top.range.left, top.range.right) == (31, 0)
        seen = set()
        for cycle in range(100):
            dut.core_ack.value = 0
            await Timer(1000, unit="ps")
            request_time = now()
            pre = {"valid": int(dut.core_stb.value), "write": int(dut.core_we.value),
                   "select": int(dut.core_sel.value), "address": int(top.value),
                   "mem_instr": int(instr.value)}
            emit(kind="request", cycle=cycle, time_ps=request_time, **pre)
            response = {0: 0x00000013, 4: 0x00000013, 8: 0x0000006F}.get(pre["address"], 0)
            if pre["valid"] and not pre["write"]:
                dut.core_data_in.value = response
                dut.core_ack.value = 1
            await Timer(1, unit="ps")
            response_time = now()
            emit(kind="response", cycle=cycle, time_ps=response_time,
                 ack=int(dut.core_ack.value), data=response)
            await Timer(999, unit="ps")
            await ReadOnly()
            sample_time = now()
            valid, ack = int(dut.core_stb.value), int(dut.core_ack.value)
            write, select = int(dut.core_we.value), int(dut.core_sel.value)
            address, instruction = int(top.value), int(instr.value)
            qualifies = (pre["valid"] == valid == ack == instruction == 1
                         and pre["write"] == write == 0 and pre["select"] == select == 0
                         and pre["address"] == address)
            row = None
            if qualifies and address not in seen:
                bits, top_bits = str(internal.value).lower(), str(top.value).lower()
                row = {"kind": "live", "cycle": cycle, "time_ps": sample_time,
                       "phase": "ReadOnly", "top_path": dut._path, "instance_path": processor._path,
                       "instance_count": len(instances), "path": internal._path, "width": len(internal),
                       "range": "[31:0]", "bits": bits, "known_mask": mask(bits),
                       "core_addr_path": top._path, "core_addr_width": len(top),
                       "core_addr_range": "[31:0]", "core_addr_bits": top_bits,
                       "core_addr_known_mask": mask(top_bits), "mem_instr_path": instr._path,
                       "mem_instr": instruction}
            await Timer(1, unit="ps")
            edge_time = now()
            dut.sys_clk.value = 1
            await Timer(1000, unit="ps")
            if qualifies:
                emit(kind="accepted_fetch", cycle=cycle, address=address,
                     request_time_ps=request_time, response_time_ps=response_time,
                     sample_time_ps=sample_time, edge_time_ps=edge_time,
                     pre_edge=pre, valid=valid, ack=ack, write=write, select=select,
                     mem_instr=instruction, response_data=response)
                if row is not None:
                    emit(**row)
                    seen.add(address)
            dut.sys_clk.value = 0
            await Timer(3000, unit="ps")
            if len(seen) >= 2:
                break
        assert len(seen) >= 2, f"only {seen} accepted instruction addresses"
