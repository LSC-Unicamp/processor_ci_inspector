"""Bounded, fixture-specific PicoRV32 live capture and source-only admission checks."""

import json
import os
import re
from pathlib import Path


EXPECTED_PATH = "processorci_top.Processor.mem_addr"
CHECKPOINTS_PS = (5000, 100000)


def parse_selected_vcd(path):
    """Read complete declarations and all selected-ID events in physical ps."""
    declarations, scope, events = [], [], []
    scale, tick, in_header, selected_id = None, 0, True, None
    lines = Path(path).read_text(encoding="ascii").splitlines()
    for line in lines:
        value = line.strip()
        if in_header:
            if value.startswith("$timescale"):
                content = value.removeprefix("$timescale").replace("$end", "").strip()
                if not content:
                    content = lines[lines.index(line) + 1].strip()
                match = re.fullmatch(r"(\d+)\s*(s|ms|us|ns|ps|fs)", content)
                if not match:
                    raise ValueError("unknown VCD time unit")
                numerator, unit = int(match[1]), match[2]
                factor = {"s": 10**12, "ms": 10**9, "us": 10**6, "ns": 10**3, "ps": 1, "fs": 0.001}[unit]
                scale = numerator * factor
                if not isinstance(scale, int) or scale < 1:
                    raise ValueError("unsupported sub-ps VCD time unit")
            elif value.startswith("$scope "):
                scope.append(value.split()[2])
            elif value == "$upscope $end":
                scope.pop()
            elif value.startswith("$var "):
                parts = value.split()
                declarations.append({"path": ".".join([*scope, parts[4]]),
                                     "width": int(parts[2]), "id": parts[3],
                                     "range": parts[5] if len(parts) > 6 else ""})
            elif value == "$enddefinitions $end":
                in_header = False
                selected = [d for d in declarations if d["path"] == EXPECTED_PATH]
                if len(selected) != 1 or sum(d["id"] == selected[0]["id"] for d in declarations) != 1:
                    raise ValueError("non-unique selected declaration or ID")
                selected_id = selected[0]["id"]
        elif value.startswith("#"):
            tick = int(value[1:])
        elif value.startswith("b"):
            parts = value.split()
            if len(parts) == 2 and parts[1] == selected_id:
                bits = parts[0][1:].lower().zfill(32)
                events.append({"time_ps": tick * scale, "id": selected_id,
                               "bits": bits, "known_mask": "".join("f" if all(c in "01" for c in bits[i:i+4]) else "0" for i in range(0, 32, 4))})
    if in_header or scale is None or tick * scale < max(CHECKPOINTS_PS):
        raise ValueError("incomplete VCD declarations or timescale")
    if any(a["time_ps"] == b["time_ps"] and a["bits"] != b["bits"] for a, b in zip(events, events[1:])):
        raise ValueError("ambiguous same-time selected events")
    return declarations, events, scale


def admit(record, *, source_hashes, expected_hashes, wrapper_text, declarations,
          events, trace_hash):
    """Admit only the independently attributed source/live/settled trace tuple."""
    if source_hashes != expected_hashes or not trace_hash or trace_hash != record.get("trace_sha256"):
        return False
    if len(re.findall(r"\bpicorv32\s+Processor\s*\(", wrapper_text)) != 1:
        return False
    if len(re.findall(r"\.mem_addr\s*\(\s*core_addr\s*\)", wrapper_text)) != 1:
        return False
    selected = [d for d in declarations if d["path"] == EXPECTED_PATH]
    if len(selected) != 1 or selected[0]["width"] != 32 or selected[0]["range"] != "[31:0]":
        return False
    identifier = selected[0]["id"]
    if not identifier or sum(d["id"] == identifier for d in declarations) != 1:
        return False
    rows = record.get("live", [])
    if len(rows) != 2 or [r.get("time_ps") for r in rows] != list(CHECKPOINTS_PS):
        return False
    for row in rows:
        if (row.get("phase") != "ReadOnly" or row.get("top_path") != "processorci_top"
                or row.get("instance_path") != "processorci_top.Processor"
                or row.get("path") != EXPECTED_PATH or row.get("width") != 32
                or row.get("range") != "[31:0]" or row.get("core_addr_path") != "processorci_top.core_addr"
                or row.get("core_addr_width") != 32 or row.get("known_mask") != "ffffffff"
                or row.get("core_addr_known_mask") != "ffffffff"):
            return False
        matching = [e for e in events if e["time_ps"] <= row["time_ps"]]
        if not matching:
            return False
        latest = matching[-1]
        if (latest["id"] != identifier or latest["bits"] != row["bits"]
                or latest["known_mask"] != row["known_mask"]
                or row["core_addr_bits"] != row["bits"]):
            return False
        same_time = [e for e in events if e["time_ps"] == latest["time_ps"] and e["id"] == identifier]
        if len({e["bits"] for e in same_time}) > 1:
            return False
    return True


def test_source_only_mutation_controls():
    """Exercise rejection without starting a simulator or converting a trace."""
    import copy
    import hashlib
    import subprocess
    fixture = json.loads((Path(__file__).parent / "fixtures/m2_picorv32_binding_excerpt.json").read_text())
    record = fixture["binding"]
    hashes = fixture["source_hashes"]
    source_paths = {"published_config": Path("/home/gabcro/Code/Processor_CI/RV-Bench/config/cores/picorv32.json"),
                    "core_top": Path("/home/gabcro/Code/Processor_CI/RV-Bench/cores/picorv32/picorv32.v"),
                    "wrapper": Path("/home/gabcro/Code/Processor_CI/wrappers/picorv32.sv"),
                    "test": Path(__file__),
                    "scratch_projection": Path(json.loads((Path(__file__).parent / "fixtures/m2_picorv32_binding_excerpt.json").read_text())["scratch_root"]) / "picorv32.json"}
    assert all(hashlib.sha256(path.read_bytes()).hexdigest() == hashes[key]
               for key, path in source_paths.items())
    assert subprocess.check_output(["git", "-C", "/home/gabcro/Code/Processor_CI/RV-Bench/cores/picorv32", "rev-parse", "HEAD"], text=True).strip() == fixture["source_head"]
    wrapper = Path("/home/gabcro/Code/Processor_CI/wrappers/picorv32.sv").read_text()
    declaration = fixture["selected_declaration"]
    events = fixture["selected_events"]
    assert admit(record, source_hashes=hashes, expected_hashes=hashes,
                 wrapper_text=wrapper, declarations=[declaration], events=events,
                 trace_hash=record["trace_sha256"])
    for key in ("published_config", "core_top", "wrapper", "test", "scratch_projection"):
        changed = dict(hashes, **{key: "0" * 64})
        assert not admit(record, source_hashes=changed, expected_hashes=hashes,
                         wrapper_text=wrapper, declarations=[declaration], events=events,
                         trace_hash=record["trace_sha256"])
    for changed_wrapper in (wrapper.replace(".mem_addr     (core_addr)", ".mem_addr     (other)"),
                            wrapper.replace("picorv32 Processor (", "picorv32 Other ("),
                            wrapper.replace("picorv32 Processor (", "picorv32 Processor (); picorv32 Processor (")):
        assert not admit(record, source_hashes=hashes, expected_hashes=hashes,
                         wrapper_text=changed_wrapper, declarations=[declaration], events=events,
                         trace_hash=record["trace_sha256"])
    for field, value in (("path", "processorci_top.core_addr"), ("instance_path", "processorci_top.Other"), ("width", 31),
                         ("range", "[0:31]"), ("time_ps", 5001), ("phase", "Normal"),
                         ("core_addr_path", "processorci_top.decoy")):
        changed = copy.deepcopy(record)
        changed["live"][0][field] = value
        assert not admit(changed, source_hashes=hashes, expected_hashes=hashes,
                         wrapper_text=wrapper, declarations=[declaration], events=events,
                         trace_hash=record["trace_sha256"])
    for changed_declarations in ([dict(declaration, id="")],
                                 [dict(declaration, id="WRONG")],
                                 [dict(declaration, range="[0:31]")],
                                 [declaration, dict(declaration, path="other")]):
        assert not admit(record, source_hashes=hashes, expected_hashes=hashes,
                         wrapper_text=wrapper, declarations=changed_declarations,
                         events=events, trace_hash=record["trace_sha256"])
    changed_events = [dict(events[0], bits="1" * 32)]
    assert not admit(record, source_hashes=hashes, expected_hashes=hashes,
                     wrapper_text=wrapper, declarations=[declaration], events=changed_events,
                     trace_hash=record["trace_sha256"])
    assert not admit(record, source_hashes=hashes, expected_hashes=hashes,
                     wrapper_text=wrapper, declarations=[declaration], events=events,
                     trace_hash="0" * 64)


try:
    import cocotb
    from cocotb.triggers import ReadOnly, Timer
    from cocotb.utils import get_sim_time
except ImportError:
    cocotb = None


if cocotb is not None:
    @cocotb.test()
    async def capture_picorv32_binding(dut):
        dut.sys_clk.value = 0
        dut.rst_n.value = 0
        dut.core_data_in.value = 0x00000013
        dut.core_ack.value = 1
        log = Path(os.environ["M2_BINDING_LIVE_LOG"])

        async def capture(time_ps):
            await ReadOnly()
            instances = [h for h in dut if h._name == "Processor"]
            assert len(instances) == 1, f"Processor count: {len(instances)}"
            processor = instances[0]
            internal = processor._get("mem_addr")
            top = dut._get("core_addr")
            assert internal is not None and top is not None
            assert internal._path == EXPECTED_PATH
            assert processor._path == "processorci_top.Processor"
            assert dut._path == "processorci_top"
            assert top._path == "processorci_top.core_addr"
            assert len(internal) == len(top) == 32
            assert (internal.range.left, internal.range.right) == (31, 0)
            assert (top.range.left, top.range.right) == (31, 0)
            assert int(get_sim_time(unit="ps")) == time_ps
            bits, top_bits = str(internal.value).lower(), str(top.value).lower()
            assert re.fullmatch("[01]{32}", bits), bits
            assert re.fullmatch("[01]{32}", top_bits), top_bits
            row = {"time_ps": time_ps, "phase": "ReadOnly", "top_path": dut._path,
                   "instance_path": processor._path, "path": internal._path,
                   "width": len(internal), "range": "[31:0]", "bits": bits,
                   "known_mask": "ffffffff", "core_addr_path": top._path,
                   "core_addr_width": len(top), "core_addr_bits": top_bits,
                   "core_addr_known_mask": "ffffffff"}
            with log.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(row, sort_keys=True) + "\n")

        await Timer(5000, unit="ps")
        await capture(5000)
        await Timer(5000, unit="ps")
        dut.rst_n.value = 1
        for cycle in range(9):
            dut.sys_clk.value = 1
            await Timer(5000, unit="ps")
            dut.sys_clk.value = 0
            await Timer(5000, unit="ps")
            if cycle == 8:
                # The final checkpoint is at 100 ns after nine core cycles.
                await capture(100000)
