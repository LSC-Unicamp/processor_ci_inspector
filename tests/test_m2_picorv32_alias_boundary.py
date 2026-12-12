"""Source-only boundary for the saved PicoRV32 address-wire observations."""

import copy
import hashlib
import json
import re
from pathlib import Path


EXCERPT = Path(__file__).parent / "fixtures/m2_picorv32_clocked_reset_excerpt.json"
VCD = Path(__file__).parent / "fixtures/m2_picorv32_clocked_reset.vcd"
WRAPPER = Path("/home/gabcro/Code/Processor_CI/wrappers/picorv32.sv")
EXCERPT_SHA = "86d537d62b1b38b53d711b554d29c85947e1d222d97225e7cf77a8ea77767774"
VCD_SHA = "f5393f2708564d1a800b3a2454b95f57e71f8be3adf4d387b506f190dd03a6a0"
WRAPPER_SHA = "a65ce8b18ab0bfc84589ae9e6f52f7678566c2d45f6c423ca89ef5dc3f8d8bae"
PATHS = ("processorci_top.Processor.mem_addr", "processorci_top.core_addr", "$rootio.core_addr")
EXPECTED_EVENTS = ((0, "0" * 32), (46005, "0" * 29 + "100"))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def selected_vcd(text):
    """Extract the three measured declarations and all their vector events."""
    scopes, declarations, events = [], [], {}
    time = None
    header = True
    for raw in text.splitlines():
        line = raw.strip()
        if header:
            if line.startswith("$scope "):
                scopes.append(line.split()[2])
            elif line == "$upscope $end":
                if not scopes:
                    raise ValueError("unbalanced scope")
                scopes.pop()
            elif line.startswith("$var "):
                fields = line.split()
                if len(fields) < 6 or fields[-1] != "$end":
                    raise ValueError("malformed declaration")
                path = ".".join((*scopes, fields[4]))
                if path in PATHS:
                    if len(fields) != 7:
                        raise ValueError("malformed selected declaration")
                    declarations.append((path, int(fields[2]), fields[3], fields[5]))
            elif line == "$enddefinitions $end":
                header = False
                if len(declarations) != 3 or set(x[0] for x in declarations) != set(PATHS):
                    raise ValueError("missing or duplicate selected path")
                if len(set(x[2] for x in declarations)) != 3:
                    raise ValueError("selected IDs are not distinct")
                events = {x[2]: [] for x in declarations}
        elif line.startswith("#"):
            time = int(line[1:])
        elif line.startswith("b"):
            fields = line.split()
            if len(fields) == 2 and fields[1] in events:
                bits = fields[0][1:].lower()
                if time is None or len(bits) != 32 or set(bits) - set("01xz"):
                    raise ValueError("bad selected event")
                events[fields[1]].append((time, bits))
    if header or any(not v for v in events.values()):
        raise ValueError("incomplete selected trace")
    return declarations, events


def supports_saved_boundary(excerpt, wrapper, vcd_text):
    """Accept only this source association and same-run settled co-events."""
    try:
        if excerpt["source_verified"] is not True or excerpt["pins"]["wrapper"] != WRAPPER_SHA:
            return False
        if len(re.findall(r"\bpicorv32\s+Processor\s*\(", wrapper)) != 1:
            return False
        if len(re.findall(r"\.mem_addr\s*\(\s*core_addr\s*\)", wrapper)) != 1:
            return False
        declarations, events = selected_vcd(vcd_text)
        by_path = {path: (width, ident, extent) for path, width, ident, extent in declarations}
        if any(width != 32 or extent != "[31:0]" for width, _, extent in by_path.values()):
            return False
        if by_path[PATHS[0]][1] != excerpt["selected_declaration"]["id"]:
            return False
        for _, ident, _ in by_path.values():
            if tuple(events[ident]) != EXPECTED_EVENTS:
                return False
        if len(excerpt["live"]) != 2 or len(excerpt["waveform_checkpoints"]) != 2:
            return False
        for row, wave, expected in zip(excerpt["live"], excerpt["waveform_checkpoints"], (0, 4)):
            if (row["path"] != PATHS[0] or row["core_addr_path"] != PATHS[1]
                    or row["phase"] != "ReadOnly" or row["width"] != 32
                    or row["core_addr_width"] != 32 or row["bits"] != f"{expected:032b}"
                    or row["core_addr_bits"] != row["bits"]
                    or row["known_mask"] != "1" * 32 or row["core_addr_known_mask"] != "1" * 32
                    or wave["phase"] != "settled-at-timestamp" or wave["time_ps"] != row["time_ps"]
                    or wave["bits"] != row["bits"] or wave["id"] != by_path[PATHS[0]][1]):
                return False
            if row["time_ps"] not in (34002, 52005):
                return False
        return [row["time_ps"] for row in excerpt["live"]] == [34002, 52005]
    except (KeyError, IndexError, TypeError, ValueError):
        return False


def test_saved_pico_address_alias_boundary():
    assert sha(EXCERPT.read_bytes()) == EXCERPT_SHA
    assert sha(VCD.read_bytes()) == VCD_SHA
    assert sha(WRAPPER.read_bytes()) == WRAPPER_SHA
    excerpt = json.loads(EXCERPT.read_text())
    wrapper = WRAPPER.read_text()
    vcd = VCD.read_text()
    assert excerpt["artifacts"]["dump.vcd"]["sha256"] == VCD_SHA
    assert supports_saved_boundary(excerpt, wrapper, vcd)

    changed = copy.deepcopy(excerpt)
    changed["live"][1]["core_addr_bits"] = "0" * 32
    assert not supports_saved_boundary(changed, wrapper, vcd)
    changed = copy.deepcopy(excerpt)
    changed["live"][0]["phase"] = "Normal"
    assert not supports_saved_boundary(changed, wrapper, vcd)
    changed = copy.deepcopy(excerpt)
    changed["waveform_checkpoints"][1]["time_ps"] += 1
    assert not supports_saved_boundary(changed, wrapper, vcd)
    assert not supports_saved_boundary(excerpt, wrapper.replace(".mem_addr     (core_addr)",
                                                             ".mem_addr     (decoy)"), vcd)
    assert not supports_saved_boundary(excerpt, wrapper, vcd.replace("0 core_addr [31:0]",
                                                                  "D core_addr [31:0]"))
    assert not supports_saved_boundary(excerpt, wrapper, vcd.replace("0 core_addr [31:0]",
                                                                  "0 core_addr [0:31]"))
    assert not supports_saved_boundary(excerpt, wrapper, vcd.replace("#46005\n", "#46006\n"))
    assert not supports_saved_boundary(excerpt, wrapper, vcd.replace("b00000000000000000000000000000100 0",
                                                                  "b00000000000000000000000000001000 0"))
