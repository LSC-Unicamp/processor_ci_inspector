"""One counted public-provider replay of the pinned PicoRV32 saved FST."""

import hashlib
import json
from pathlib import Path

from src import fst_observation_reader as reader
from src.observation_contract import Binding, Request, select_observation
from src.observation_provider import FstCapture, observe


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/fixtures"
CORE = Path("/home/gabcro/Code/Processor_CI/RV-Bench/cores/picorv32/picorv32.v")
FST = FIXTURES / "m2_picorv32_public_saved_fst.fst"
VCD = FIXTURES / "m2_picorv32_public_saved_fst.vcd"
LIVE = FIXTURES / "m2_picorv32_public_saved_fst_live.jsonl"
EXCERPT = FIXTURES / "m2_picorv32_public_read_batch_retry_excerpt.json"
SOURCE_SHA = "0836050971b3c6cdd28ac3b1e5719a67fb645161912bef1e472e63995ceb0622"
FST_SHA = "df1267e11d629c9606a574caf90eafb4fc93a0e2e0f3b6663eb5cdcb835f4f2a"
VCD_SHA = "ee122492516fe96a156b0cb1333d6b35b7dc038b5fa0de88428af8a57c497f6d"
LIVE_SHA = "b94918de6d5849f9e8c053b52236e5deb0c6c03a5773fc2fd0d5084b9e117698"
EXCERPT_SHA = "c18abacd2dc5e5736c05f39ff33c99c70cd4b30158b0371dd0c6f4e01db77d90"
CONVERTER_SHA = "727e1d46c9e0163a2e9fe393dfaab5b73f13915d98d433ffbfc3456ba678c622"
PATH = "processorci_top.Processor.mem_addr"


def pinned_bytes(path, digest):
    data = path.read_bytes()
    assert hashlib.sha256(data).hexdigest() == digest
    return data


def request(time_ps, phase="settled-at-timestamp"):
    return Request("Processor.mem_addr", SOURCE_SHA, time_ps, phase, None, 32)


def test_one_counted_public_saved_fst_replay(monkeypatch):
    vcd = pinned_bytes(VCD, VCD_SHA)
    pinned_bytes(FST, FST_SHA)
    pinned_bytes(CORE, SOURCE_SHA)
    live_bytes = pinned_bytes(LIVE, LIVE_SHA)
    excerpt = json.loads(pinned_bytes(EXCERPT, EXCERPT_SHA))
    assert reader.CONVERTER == Path("/usr/bin/fst2vcd")
    pinned_bytes(reader.CONVERTER, CONVERTER_SHA)
    assert reader.CONVERTER_SHA256 == CONVERTER_SHA
    assert reader.PICO_CONVERSIONS[FST_SHA] == VCD_SHA

    rows = [json.loads(line) for line in live_bytes.splitlines() if line]
    live = [row for row in rows if row["kind"] == "live"]
    assert [row["time_ps"] for row in live] == [34002, 52005]
    assert live == excerpt["live"]
    binding = Binding("Processor.mem_addr", SOURCE_SHA, None, 32, PATH, PATH, ("D",), True)
    capture = FstCapture(CORE, FST, SOURCE_SHA, FST_SHA, VCD_SHA)

    # Count the actual subprocess entry, including an unsuccessful execution.
    original_run = reader.subprocess.run
    executions = 0

    def counted_run(*args, **kwargs):
        nonlocal executions
        assert args[0] == (str(reader.CONVERTER), str(FST))
        executions += 1
        assert executions == 1, "conversion budget exceeded"
        return original_run(*args, **kwargs)

    monkeypatch.setattr(reader.subprocess, "run", counted_run)
    selected = observe(request(34002), binding, capture_format="fst", capture=capture)
    assert executions == 1
    assert selected.reader_reason is None

    for row, time_ps, bits in zip(live, (34002, 52005), ("0" * 32, "0" * 29 + "100")):
        assert row["request"] == vars(request(time_ps, "ReadOnly"))
        assert row["address"] == int(bits, 2)
        assert (row["candidate"]["source"], row["candidate"]["source_digest"],
                row["candidate"]["observed_path"], row["candidate"]["index"],
                row["candidate"]["width"], row["candidate"]["phase"],
                row["candidate"]["phase_verified"], row["candidate"]["bits"]) == (
                    "live", SOURCE_SHA, PATH, None, 32, "ReadOnly", True, bits)
        assert (row["selection"]["selected_source"], row["selection"]["known_mask"],
                row["selection"]["bits"], row["selection"]["phase"],
                row["selection"]["observed_path"], row["selection"]["time_ps"]) == (
                    "live", "1" * 32, bits, "ReadOnly", PATH, time_ps)

        # This consumes only committed VCD bytes, never a converter subprocess.
        waveform = reader.parse_vcd(vcd, request(time_ps), binding)
        assert waveform.reason is None
        candidate = waveform.candidate
        assert candidate is not None
        assert (candidate.source, candidate.source_digest, candidate.observed_path,
                candidate.index, candidate.width, candidate.phase,
                candidate.phase_verified, candidate.element_ids, candidate.time_ps,
                candidate.time_ticks, candidate.time_unit_ps_proofs,
                candidate.bits) == ("waveform", SOURCE_SHA, PATH, None, 32,
                                    "settled-at-timestamp", True, ("D",),
                                    time_ps, time_ps, (1,), bits)
        assert select_observation(request(time_ps), binding, (candidate,)).known_mask == "1" * 32

    assert (selected.selection.selected_source, selected.selection.observed_path,
            selected.selection.bits, selected.selection.known_mask,
            selected.selection.phase, selected.selection.time_ps) == (
                "waveform", PATH, live[0]["candidate"]["bits"], "1" * 32,
                "settled-at-timestamp", 34002)
    readonly = select_observation(request(52005, "ReadOnly"), binding,
                                  (reader.parse_vcd(vcd, request(52005), binding).candidate,))
    assert readonly.selected_source == "unresolved"
    assert [(item.source, item.reason) for item in readonly.rejected] == [
        ("waveform", "phase_mismatch")]
    assert executions == 1
