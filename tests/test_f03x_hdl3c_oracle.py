"""Pure checks for the pinned F03x image; no simulator or Wrapper report."""

import hashlib
import json
from pathlib import Path


FIXTURE = Path(__file__).parent / "fixtures" / "f03x_hdl3c_oracle.json"


def test_f03x_pinned_image_and_oracle():
    oracle = json.loads(FIXTURE.read_text())
    image = Path(oracle["image_path"]).read_bytes()
    assert hashlib.sha256(image).hexdigest() == oracle["image_sha256"]
    words = [int(line, 16) for line in image.decode("ascii").splitlines()]
    assert words == [0x00500593, 0x00000013, 0x00000013, 0x00000013,
                     0x02B02E23, 0x00000013, 0x00000013, 0x00000013]

    addi, store = words[0], words[4]
    a = oracle["addi"]
    assert (addi & 0x7f, (addi >> 12) & 7, (addi >> 7) & 31,
            (addi >> 15) & 31, (addi >> 20) & 0xfff) == (
                int(a["opcode"], 16), a["funct3"], a["rd"], a["rs1"], a["signed_imm"])
    assert a["result_a1"] == a["signed_imm"]  # rs1 is x0

    s = oracle["store"]
    store_imm = (((store >> 25) & 0x7f) << 5) | ((store >> 7) & 0x1f)
    assert (store & 0x7f, (store >> 12) & 7, (store >> 15) & 31,
            (store >> 20) & 31, store_imm) == (
                int(s["opcode"], 16), s["funct3"], s["rs1"], s["rs2"], s["signed_imm"])
    assert int(s["byte_address"], 16) == store_imm
    assert int(s["aligned_bus_address"], 16) == store_imm & ~3
    assert int(s["byte_enable"], 16) == 0xf
    assert int(s["write_data"], 16) == a["result_a1"]

    assert int(oracle["boot_pc_raw"], 16) == 0x80
    assert int(oracle["fetch_address_subtract"], 16) == 0x80
    for index, (entry, word) in enumerate(zip(oracle["words"], words, strict=True)):
        assert int(entry["logical_address"], 16) == index * 4
        assert int(entry["raw_pc"], 16) == 0x80 + index * 4
        assert int(entry["raw_pc"], 16) - 0x80 == int(entry["logical_address"], 16)
        assert int(entry["word"], 16) == word
    assert oracle["observation"]["required_fetch_pairs"] == [
        "0x00000000:00500593", "0x00000010:02b02e23"]
