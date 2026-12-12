"""Bounded PicoRV32 instruction progression and saved-artifact admission controls."""
import copy
import hashlib
import json
import os
import re
from pathlib import Path

EXPECTED_PATH = "processorci_top.Processor.mem_addr"
TOP_PATH = "processorci_top.core_addr"
SOURCE_PATHS = {
    "published_config": Path("/home/gabcro/Code/Processor_CI/RV-Bench/config/cores/picorv32.json"),
    "core_top": Path("/home/gabcro/Code/Processor_CI/RV-Bench/cores/picorv32/picorv32.v"),
    "wrapper": Path("/home/gabcro/Code/Processor_CI/wrappers/picorv32.sv"),
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def known_mask(bits):
    return "".join("1" if bit in "01" else "0" for bit in bits)


def parse_vcd(path):
    """Parse complete declarations and selected events in physical picoseconds."""
    lines = Path(path).read_text(encoding="ascii").splitlines()
    declarations, scope, events = [], [], []
    tick = scale = None
    header = True
    selected_id = None
    for line in lines:
        value = line.strip()
        if header:
            if value.startswith("$timescale"):
                content = value.replace("$timescale", "").replace("$end", "").strip()
                if not content:
                    continue
                match = re.fullmatch(r"(\d+)\s*(s|ms|us|ns|ps)", content)
                if not match:
                    raise ValueError("unsupported timescale")
                scale = int(match[1]) * {"s": 10**12, "ms": 10**9, "us": 10**6,
                                         "ns": 10**3, "ps": 1}[match[2]]
            elif scale is None and re.fullmatch(r"\d+\s*(s|ms|us|ns|ps)", value):
                unit = re.fullmatch(r"(\d+)\s*(s|ms|us|ns|ps)", value)
                scale = int(unit[1]) * {"s": 10**12, "ms": 10**9, "us": 10**6,
                                         "ns": 10**3, "ps": 1}[unit[2]]
            elif value.startswith("$scope "):
                scope.append(value.split()[2])
            elif value == "$upscope $end":
                scope.pop()
            elif value.startswith("$var "):
                parts = value.split()
                declarations.append({"path": ".".join((*scope, parts[4])), "width": int(parts[2]),
                                     "id": parts[3], "range": parts[5] if len(parts) > 6 else ""})
            elif value == "$enddefinitions $end":
                header = False
                selected = [d for d in declarations if d["path"] == EXPECTED_PATH]
                if len(selected) != 1:
                    raise ValueError("selected declaration count")
                selected_id = selected[0]["id"]
        elif value.startswith("#"):
            tick = int(value[1:])
        elif value.startswith("b"):
            parts = value.split()
            if len(parts) == 2 and parts[1] == selected_id:
                bits = parts[0][1:].lower().zfill(32)
                if len(bits) != 32 or any(c not in "01xz" for c in bits):
                    raise ValueError("selected event width or bits")
                events.append({"time_ps": tick * scale, "id": selected_id,
                               "bits": bits, "known_mask": known_mask(bits)})
    if header or scale is None or tick is None or not events:
        raise ValueError("incomplete VCD")
    return declarations, events, scale, tick * scale


def admit_static(fixture, wrapper_text, declarations, events):
    """Validate saved source, command, and trace identity independently of outcome."""
    source = fixture.get("source_hashes", {})
    if any(sha(path) != source.get(key) for key, path in SOURCE_PATHS.items()):
        return False
    if fixture.get("source_head") != "87c89acc18994c8cf9a2311e871818e87d304568":
        return False
    for key in ("run_test", "makefile", "verilator", "fst2vcd", "scratch_projection"):
        if not re.fullmatch(r"[0-9a-f]{64}", source.get(key, "")):
            return False
    root = Path(fixture.get("scratch_root", "/nonexistent"))
    for key, filename in (("run_test", "run_test_source.py"), ("makefile", "Makefile"),
                          ("verilator", "/usr/bin/verilator"), ("fst2vcd", "/usr/bin/fst2vcd"),
                          ("scratch_projection", "picorv32.json")):
        path = Path(filename) if filename.startswith("/") else root / filename
        if not path.is_file() or sha(path) != source[key]:
            return False
    if not all(fixture.get("pins", {}).get(k) == v for k, v in {
        "verilator_version": "5.054", "cocotb_version": "2.1.0",
        "config_sim_files": None, "simulation_define": "SIMULATION"}.items()):
        return False
    if len(re.findall(r"\bpicorv32\s+Processor\s*\(", wrapper_text)) != 1:
        return False
    for port, wire in (("mem_addr", "core_addr"), ("mem_valid", "core_stb"),
                       ("mem_ready", "_core_ack"), ("mem_rdata", "_core_data_in")):
        if len(re.findall(r"\." + port + r"\s*\(\s*" + wire + r"\s*\)", wrapper_text)) != 1:
            return False
    if len(re.findall(r"\.mem_instr\s*\(\s*\)", wrapper_text)) != 1:
        return False
    selected = [d for d in declarations if d.get("path") == EXPECTED_PATH]
    if len(selected) != 1 or selected[0].get("width") != 32 or selected[0].get("range") != "[31:0]":
        return False
    identifier = selected[0].get("id")
    if not identifier or sum(d.get("id") == identifier for d in declarations) != 1:
        return False
    if not events or any(e.get("id") != identifier for e in events):
        return False
    if any(a["time_ps"] > b["time_ps"] or (a["time_ps"] == b["time_ps"] and a != b)
           for a, b in zip(events, events[1:])):
        return False
    if fixture.get("trace_sha256") != sha(root / "dump.fst"):
        return False
    for filename, meta in fixture.get("artifact_hashes", {}).items():
        path = root / filename
        if not path.is_file() or sha(path) != meta.get("sha256") or path.stat().st_size != meta.get("size"):
            return False
    if "dump.fst" not in fixture.get("artifact_hashes", {}) or "dump.vcd" not in fixture.get("artifact_hashes", {}):
        return False
    try:
        saved_declarations, saved_events, scale, final_time = parse_vcd(root / "dump.vcd")
    except (OSError, ValueError):
        return False
    if declarations != saved_declarations or events != saved_events:
        return False
    if fixture.get("vcd_timescale_ps") != scale or fixture.get("vcd_final_time_ps") != final_time:
        return False
    try:
        argv_rows = [json.loads(line) for line in (root / "frontend_argv.jsonl").read_text().splitlines()]
    except (OSError, ValueError):
        return False
    compile_rows = [row for row in argv_rows if "-cc" in row]
    if len(compile_rows) != 1 or compile_rows[0] != fixture.get("compile_argv"):
        return False
    argv = compile_rows[0]
    source_order = [str(SOURCE_PATHS["core_top"]),
                    "/home/gabcro/Code/Processor_CI/wrappers/internal/ahblite_to_wishbone.sv",
                    "/home/gabcro/Code/Processor_CI/wrappers/internal/axi4lite_to_wishbone.sv",
                    "/home/gabcro/Code/Processor_CI/wrappers/internal/axi4_to_wishbone.sv",
                    str(SOURCE_PATHS["wrapper"])]
    if [x for x in argv if x.startswith("/") and x.endswith((".v", ".sv"))] != source_order:
        return False
    if [x for x in argv if x.startswith("-D")] != ["-DSIMULATION"]:
        return False
    for flag in ("--vpi", "--public-flat-rw", "--trace", "--trace-structs",
                 "--trace-underscore", "--trace-fst"):
        if argv.count(flag) != 1:
            return False
    if argv[argv.index("--top-module") + 1] != "processorci_top":
        return False
    return True


def admit(fixture, wrapper_text, declarations, events):
    """Require two attributed accepted fetches and matching phase-distinct values."""
    if not admit_static(fixture, wrapper_text, declarations, events):
        return False
    identifier = next(d["id"] for d in declarations if d["path"] == EXPECTED_PATH)
    handshakes = fixture.get("handshakes", [])
    live = fixture.get("live", [])
    settled = fixture.get("waveform_checkpoints", [])
    if len(handshakes) < 2 or len(live) != 2 or len(settled) != 2:
        return False
    instruction = [h for h in handshakes if h.get("mem_instr") == 1]
    if len({h.get("address") for h in instruction}) < 2:
        return False
    if [h.get("address") for h in instruction[:2]] != [0, 4]:
        return False
    for h in handshakes:
        if (h.get("valid") != 1 or h.get("ack") != 1 or h.get("write") != 0
                or h.get("select") != 0 or h.get("cycle", -1) >= 100
                or h.get("edge_time_ps", 10**6) > 10**6):
            return False
    for row, wave, h in zip(live, settled, instruction[:2]):
        if (row.get("phase") != "ReadOnly" or wave.get("phase") != "settled-at-timestamp"
                or row.get("time_ps") != wave.get("time_ps")
                or row.get("time_ps") != h.get("sample_time_ps")
                or row.get("edge_time_ps") != h.get("edge_time_ps")
                or row.get("cycle") != h.get("cycle")
                or row.get("top_path") != "processorci_top"
                or row.get("instance_path") != "processorci_top.Processor"
                or row.get("instance_count") != 1 or row.get("path") != EXPECTED_PATH
                or row.get("width") != 32 or row.get("range") != "[31:0]"
                or row.get("core_addr_path") != TOP_PATH or row.get("core_addr_width") != 32
                or row.get("core_addr_range") != "[31:0]"
                or row.get("mem_instr_path") != "processorci_top.Processor.mem_instr"
                or row.get("mem_instr") != 1 or row.get("valid") != 1
                or row.get("ack") != 1 or row.get("write") != 0
                or row.get("select") != 0 or row.get("address") != h.get("address")
                or row.get("bits") != f'{h["address"]:032b}'
                or row.get("core_addr_bits") != row.get("bits")
                or row.get("known_mask") != "1" * 32
                or row.get("core_addr_known_mask") != "1" * 32):
            return False
        prior = [e for e in events if e["time_ps"] <= row["time_ps"]]
        if not prior:
            return False
        latest = prior[-1]
        if (wave.get("last_event_time_ps") != latest["time_ps"]
                or wave.get("bits") != latest["bits"] or wave.get("known_mask") != latest["known_mask"]
                or latest["bits"] != row["bits"] or latest["known_mask"] != row["known_mask"]):
            return False
    if fixture.get("result", {}).get("xml_cases") != 1 or fixture["result"].get("xml_failures") != 0 or fixture["result"].get("xml_errors") != 0:
        return False
    if fixture.get("result", {}).get("exit_code") != 0:
        return False
    return True


def test_saved_artifact_controls():
    fixture = json.loads((Path(__file__).parent / "fixtures/m2_picorv32_progression_excerpt.json").read_text())
    wrapper = SOURCE_PATHS["wrapper"].read_text()
    declarations = fixture["selected_declarations"]
    events = fixture["selected_events"]
    expected = fixture["source_verified"]
    assert admit_static(fixture, wrapper, declarations, events)
    assert admit(fixture, wrapper, declarations, events) is expected
    for key in fixture["source_hashes"]:
        changed = copy.deepcopy(fixture)
        changed["source_hashes"][key] = "0" * 64
        assert not admit_static(changed, wrapper, declarations, events)
    for key in ("verilator_version", "cocotb_version", "config_sim_files", "simulation_define"):
        changed = copy.deepcopy(fixture)
        changed["pins"][key] = "bad"
        assert not admit_static(changed, wrapper, declarations, events)
    changed = copy.deepcopy(fixture)
    changed["compile_argv"][changed["compile_argv"].index("-DSIMULATION")] = "-DOTHER"
    assert not admit_static(changed, wrapper, declarations, events)
    for changed_wrapper in (wrapper.replace(".mem_addr     (core_addr)", ".mem_addr     (decoy)"),
                            wrapper.replace("picorv32 Processor (", "picorv32 Other ("),
                            wrapper.replace("picorv32 Processor (", "picorv32 Processor (); picorv32 Processor (")):
        assert not admit_static(fixture, changed_wrapper, declarations, events)
    for changed_decls in ([dict(declarations[0], id="wrong"), *declarations[1:]],
                          [dict(declarations[0], range="[0:31]"), *declarations[1:]],
                          [*declarations, dict(fixture["selected_declaration"], path="decoy")]):
        assert not admit_static(fixture, wrapper, changed_decls, events)
    changed_events = copy.deepcopy(events)
    changed_events[-1]["bits"] = "1" * 32
    assert not admit_static(fixture, wrapper, declarations, changed_events)
    for mutation in (lambda f: f["handshakes"].append({"mem_instr": 0}),
                     lambda f: f["live"].append({"path": TOP_PATH, "phase": "Normal"}),
                     lambda f: f["waveform_checkpoints"].append({"phase": "ReadOnly"})):
        changed = copy.deepcopy(fixture)
        mutation(changed)
        assert not admit(changed, wrapper, declarations, events)
    if not expected:
        return
    for key in fixture["source_hashes"]:
        changed = copy.deepcopy(fixture)
        changed["source_hashes"][key] = "0" * 64
        assert not admit(changed, wrapper, declarations, events)
    for key in ("verilator_version", "cocotb_version", "config_sim_files", "simulation_define"):
        changed = copy.deepcopy(fixture)
        changed["pins"][key] = "bad"
        assert not admit(changed, wrapper, declarations, events)
    for changed_wrapper in (wrapper.replace(".mem_addr     (core_addr)", ".mem_addr     (decoy)"),
                            wrapper.replace("picorv32 Processor (", "picorv32 Other ("),
                            wrapper.replace("picorv32 Processor (", "picorv32 Processor (); picorv32 Processor (")):
        assert not admit(fixture, changed_wrapper, declarations, events)
    for field, value in (("path", TOP_PATH), ("instance_path", "processorci_top.Other"),
                         ("instance_count", 2), ("width", 31), ("range", "[0:31]"),
                         ("time_ps", -1), ("phase", "Normal"), ("core_addr_path", "decoy"),
                         ("mem_instr", 0), ("address", 8)):
        changed = copy.deepcopy(fixture)
        changed["live"][0][field] = value
        assert not admit(changed, wrapper, declarations, events)
    for changed_decls in ([dict(declarations[0], id="wrong")],
                          [dict(declarations[0], range="[0:31]")],
                          [*declarations, dict(declarations[0], path="decoy")]):
        assert not admit(fixture, wrapper, changed_decls, events)
    changed_events = copy.deepcopy(events)
    changed_events[-1]["bits"] = "1" * 32
    assert not admit(fixture, wrapper, declarations, changed_events)
    for mutation in (lambda f: f["handshakes"].pop(0),
                     lambda f: f["handshakes"].insert(0, copy.deepcopy(f["handshakes"][0])),
                     lambda f: f["handshakes"][0].update(mem_instr=0),
                     lambda f: f["handshakes"][1].update(address=0)):
        changed = copy.deepcopy(fixture)
        mutation(changed)
        assert not admit(changed, wrapper, declarations, events)


try:
    import cocotb
    from cocotb.triggers import ReadOnly, Timer
    from cocotb.utils import get_sim_time
except ImportError:
    cocotb = None


if cocotb is not None:
    @cocotb.test()
    async def capture_progression(dut):
        log = Path(os.environ["M2_PROGRESSION_LIVE_LOG"])
        dut.sys_clk.value = 0
        dut.rst_n.value = 0
        dut.core_ack.value = 0
        dut.core_data_in.value = 0
        await Timer(10000, unit="ps")
        dut.rst_n.value = 1
        instances = [h for h in dut if h._name == "Processor"]
        assert len(instances) == 1
        processor = instances[0]
        internal = processor._get("mem_addr")
        instr = processor._get("mem_instr")
        top = dut._get("core_addr")
        assert internal is not None and instr is not None and top is not None
        assert internal._path == EXPECTED_PATH
        assert instr._path == "processorci_top.Processor.mem_instr"
        assert top._path == TOP_PATH
        assert len(internal) == len(top) == 32
        assert (internal.range.left, internal.range.right) == (31, 0)
        assert (top.range.left, top.range.right) == (31, 0)
        accepted = set()
        for cycle in range(100):
            # Low phase: observe request, then drive the response before the rising edge.
            dut.core_ack.value = 0
            await Timer(1000, unit="ps")
            request = int(dut.core_stb.value)
            address = int(top.value) if request else 0
            instruction = int(instr.value) if request else 0
            write = int(dut.core_we.value) if request else 0
            select = int(dut.core_sel.value) if request else 0
            response = {0: 0x00000013, 4: 0x00000013, 8: 0x0000006f}.get(address, 0)
            if request and not write:
                dut.core_data_in.value = response
                dut.core_ack.value = 1
            await Timer(1000, unit="ps")
            await ReadOnly()
            now = int(get_sim_time(unit="ps"))
            valid = int(dut.core_stb.value)
            ack = int(dut.core_ack.value)
            instruction = int(instr.value)
            address = int(top.value)
            write = int(dut.core_we.value)
            select = int(dut.core_sel.value)
            edge_time = now + 1
            if valid and ack:
                handshake = {"kind": "handshake", "cycle": cycle, "sample_time_ps": now,
                             "edge_time_ps": edge_time, "address": address, "select": select,
                             "write": write, "response_data": response, "valid": valid,
                             "ack": ack, "mem_instr": instruction}
                with log.open("a") as file:
                    file.write(json.dumps(handshake, sort_keys=True) + "\n")
                if instruction and address not in accepted:
                    bits, top_bits = str(internal.value).lower(), str(top.value).lower()
                    row = {"kind": "live", "cycle": cycle, "time_ps": now,
                           "edge_time_ps": edge_time, "phase": "ReadOnly",
                           "top_path": dut._path, "instance_path": processor._path,
                           "instance_count": len(instances), "path": internal._path,
                           "width": len(internal), "range": "[31:0]", "bits": bits,
                           "known_mask": known_mask(bits), "core_addr_path": top._path,
                           "core_addr_width": len(top), "core_addr_range": "[31:0]",
                           "core_addr_bits": top_bits, "core_addr_known_mask": known_mask(top_bits),
                           "mem_instr_path": instr._path, "mem_instr": instruction,
                           "valid": valid, "ack": ack, "write": write, "select": select,
                           "address": address}
                    with log.open("a") as file:
                        file.write(json.dumps(row, sort_keys=True) + "\n")
                    accepted.add(address)
            await Timer(1, unit="ps")
            dut.sys_clk.value = 1
            await Timer(4000, unit="ps")
            dut.sys_clk.value = 0
            await Timer(3000, unit="ps")
            if len(accepted) >= 2:
                break
        assert len(accepted) >= 2, f"only {accepted} accepted instruction addresses"
