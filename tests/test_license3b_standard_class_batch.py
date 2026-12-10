"""Exact BSD and Apache documents selected from the LICENSE-3B class review."""

import hashlib
import re
from pathlib import Path

import pytest

from src.license_discovery import _document_ids, discover_licenses


_ROOT = Path(__file__).resolve().parents[1] / "src/license_text_reference"
_PINS = {
    "bsd3-minimax.txt": ("BSD-3-Clause", "3616c701067d64dd81f332216943117f5294e977002d265c274bcd777703d3ee"),
    "bsd3-nf5.txt": ("BSD-3-Clause", "5d8a14a17e4ac9c60821570fc17a196cb93c51bfce65ccad9eab0ae8bb2bd885"),
    "bsd3-riscuinho.txt": ("BSD-3-Clause", "2947a9d3d5c11c2084124d50506fe4a4da79e326ecac316b075ee0e41e7a757d"),
    "apache-sifive-freedom-e310.txt": ("Apache-2.0", "dc7e40dac5108db5c7b8f782fa7b3aab54b70e5a8d7129301bb735b049618ea6"),
    "bsd3-ataradov-riscv.txt": ("BSD-3-Clause", "d57c6db305817693a8a8d0fcee70f8eab4d97e91776f50de3429a84ddb0a20c4"),
    "bsd2-f32c.txt": ("BSD-2-Clause", "f28cb53620cdbdbe2b29821b8d9c7ca16fa09bc42fad2c31f4ddee5494b12b7f"),
    "bsd3-homemade-riscv.txt": ("BSD-3-Clause", "347f65bdcec831e6ee01cf46ecd52bb810b914ac1618c9e00be1dc574beefbbe"),
    "bsd2-kleine-riscv.txt": ("BSD-2-Clause", "d92b016e94d3eaa1cc4c30e9b490a00dbff5f277bef48e34b1201c3f44babbd1"),
    "bsd2-mmrisc-1.txt": ("BSD-2-Clause", "4e28fad9eaf175cb9c8fb0ca2dddb40710074b6f9aac0dcdd96c1782a3192bf5"),
    "bsd3-potato.txt": ("BSD-3-Clause", "ef4dd205e906925b9182dc78c44c586403cfbf284f348864dc51e662791bbe50"),
    "bsd3-riscado-v.txt": ("BSD-3-Clause", "9457907b61181a9268e8459c7e5683e2a4e0d7a45f7d260f7093e2d12f8c133e"),
    "bsd2-riscv-invicta.txt": ("BSD-2-Clause", "805bc2b6f667ea0cd4fa8158e443278e9a753ed6525835e3400f68b4471bfe0f"),
    "bsd3-riscv-self.txt": ("BSD-3-Clause", "0ef18a3ecab48e313eb2bd16353e981a5ab00416d44e40a5688760071c9cd79d"),
    "bsd3-riscv-simple.txt": ("BSD-3-Clause", "7298bbf53a1f31a8e4fb83ca72029bce5a9f2864f7cda2d6f4273db5c6be7138"),
    "bsd3-saturn.txt": ("BSD-3-Clause", "c7c1021235a057bbe7d64702163cfe626c9fca2be6612d003072f4dd5f8be2ec"),
    "apache-tinyriscv.txt": ("Apache-2.0", "18b47f3a0cd1c80d666c68ebb3bd7dc2d292daa7d53c1feb414416d8c7be74ec"),
}


@pytest.mark.parametrize("name,expected", sorted(_PINS.items()))
def test_complete_standard_document_and_changed_grant(tmp_path, name, expected):
    identifier, digest = expected
    data = (_ROOT / name).read_bytes()
    assert hashlib.sha256(data).hexdigest() == digest
    document = tmp_path / "LICENSE"
    document.write_bytes(data)
    assert _document_ids(document) == [identifier]
    positive = discover_licenses(tmp_path, None)
    assert positive["main_license"] == identifier
    assert positive["license_status"] == "inferred"

    text = data.decode("utf-8")
    if identifier == "Apache-2.0":
        changed, replacements = re.subn("royalty-free", "noncommercial", text, count=1)
    else:
        changed, replacements = re.subn(
            r"with\s+or\s+without\s+modification", "only for noncommercial use",
            text, count=1,
        )
    assert replacements == 1
    document.write_text(changed, encoding="utf-8")
    assert _document_ids(document) == []
    negative = discover_licenses(tmp_path, None)
    assert negative["main_license"] is None
    assert negative["license_status"] == "unrecognized"
