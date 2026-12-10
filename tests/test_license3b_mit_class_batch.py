"""Pinned complete MIT variants from the LICENSE-3B class review."""

import hashlib
from pathlib import Path

import pytest

from src.license_discovery import _document_ids, discover_licenses


_ROOT = Path(__file__).resolve().parents[1] / "src/license_text_reference"
_PINS = {
    "mit-anfield.txt": "3c7ab572811969d0f6938314632bcceabbff25aaf624ce2cc62cb1ff0c741499",
    "mit-pequeno-risco-5.txt": "a199536b33b5676845f27d0fe6b571ee0625ad34c58e023e4106ff5c3df866e5",
    "mit-risc-v-angelo.txt": "788df7571fc0c62be29783dc3e95bd68e767859547d791b2f86be48439e8151c",
    "mit-riscv-rv32im-axi4-lite-soc.txt": "3e65844f5ff12121f1f23129064c896ff08e1a018394605b1ee8ecf899e4cad4",
    "mit-riscv-verilog.txt": "2daa49fd706809f87dc8fb5da228e90af39742b1ed81e77fe7019378ad7659af",
    "mit-rudi-rv32i.txt": "ff805420cf45a53937b3d169a2355114edf65da24a6e4bf2950e0bad87fd0b87",
    "mit-sparrowrv.txt": "0b879c8f19bf9fa786bc34df91e307a35cadd8d5c989d79fe3adbe73be65c20a",
    "mit-tiny-riscv-cpu.txt": "99dec4eab8fb3b144f247c43a51ef5a77cd869b51db71fe6c77b9bfa03177192",
    "mit-vexiiriscv.txt": "c47753101c83aaf26e12bd6fd57b5624db11d25fb8a4c307af9e912e0775c986",
    "mit-zhulong-riscv-cpu.txt": "2e1fd4556acac7549f16d4ea6b3ef576e270eea2a67cd0874f8ce1069dec228c",
    "mit-chiselv.txt": "08c83c7565185c5de32054a77e7bb12ade5503277f878eb448eb5c67caf73577",
    "mit-harv.txt": "cd3318ba5641c366084839bafe690b431f6f03124a5e58ec007320c61a12cbb9",
    "mit-hornet.txt": "a502b69205a406e86c2638ffe909579c9749e7e83571d6ca55f8ceea907ce7c9",
    "mit-learn-rv32i-asap.txt": "dc182cd2b1569ea793d9099b03e2d37e58a3cb85b85ade8715f2400151544d73",
    "mit-microrv32.txt": "e4e46a6f5051c8f197bda1ffe359c2211208603ec8c96824a104959144cc6038",
    "mit-mystic-riscv64.txt": "98fc929224ef1e0a0a5af4576b3eca8c765998349e0acbf1b814130dbb23b822",
    "mit-nox.txt": "819c01cc1ae450aa8d743e075069f2995bad6603c7004dab203ee17acf730c5c",
    "mit-riscv-core.txt": "61c00130f33ab372e807a94d19937416ff5a4a0f9eb914e99c5f820c12325659",
    "mit-riscv-multi-core-lotr.txt": "6e1f98479a2419c53f9f1ed9a664e875d4bba2a96e1f347864771aa6c49240d0",
    "mit-riscv-fpga.txt": "66d33d2bf3f289c23573e0bce8dadd3ff8b3fdc8a846284689467d6d3d8e244d",
    "mit-riscv-pipeline.txt": "f71033d0abff779b759e9b498e0127a3af78e27766f7c5b2c97bb45e87bb25a6",
}


@pytest.mark.parametrize("name,digest", sorted(_PINS.items()))
def test_exact_mit_document_and_substantive_mutation(tmp_path, name, digest):
    data = (_ROOT / name).read_bytes()
    assert hashlib.sha256(data).hexdigest() == digest
    text = data.decode("utf-8")
    assert text.count("without restriction") == 1

    document = tmp_path / "LICENSE"
    document.write_bytes(data)
    assert _document_ids(document) == ["MIT"]
    positive = discover_licenses(tmp_path, None)
    assert positive["main_license"] == "MIT"
    assert positive["license_status"] == "inferred"

    document.write_text(
        text.replace("without restriction", "only for noncommercial use", 1),
        encoding="utf-8",
    )
    assert _document_ids(document) == []
    negative = discover_licenses(tmp_path, None)
    assert negative["main_license"] is None
    assert negative["license_status"] == "unrecognized"
