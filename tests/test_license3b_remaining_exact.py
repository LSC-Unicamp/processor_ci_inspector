"""Source-pinned complete-text corrections from the remaining 3B differences."""

from hashlib import sha256
from pathlib import Path

import pytest

from src.license_discovery import _document_ids, discover_licenses


REFERENCES = Path(__file__).resolve().parents[1] / "src" / "license_text_reference"

# The digest is of the cited, complete document in the pinned RV-Bench checkout.
CASES = (
    ("isc-kianv.txt", "011a25f63fc0f022ee38d374c9fb42c9c2a4b8e5af72f1b1db760d5428557edd", "ISC", "for any\npurpose with or without fee", "only for noncommercial use"),
    ("isc-kianv-component.txt", "63c4cfb3a73aa3c8701e1689a58f75f702441759addc5820bee446ed56996ddf", "ISC", "for any\npurpose with or without fee", "only for noncommercial use"),
    ("isc-rudolv.txt", "0506ba997b7ccd99da3906884b441fa4f34517a262ec97746b668c9f9364f14f", "ISC", "for any\npurpose with or without fee", "only for noncommercial use"),
    ("isc-nerv.txt", "65a1427ddfbf2b2f7178d6b2f6c03baf45b74a3e47f177bff98f09acced02bf5", "ISC", "for any\npurpose with or without fee", "only for noncommercial use"),
    ("isc-yarvi.txt", "dc05e984faaca69cf63c1b58e280031782c2503cc0497f6f20d6d6a5e58f2a69", "ISC", "for any\npurpose with or without fee", "only for noncommercial use"),
    ("bsd3-riscv-mini.txt", "1f00c0e1886b11ffb7f49d30243b97a9af91bea9785ec6a8f4c7c3e62380568c", "BSD-3-Clause", "with or without\nmodification", "only without modification"),
    ("mr1-unlicense.txt", "88d9b4eb60579c191ec391ca04c16130572d7eedc4a86daa58bf28c6e14c9bcd", "Unlicense", "for any purpose, commercial or non-commercial", "only for noncommercial purposes"),
    ("mit-risc-v-pipelined-processor.txt", "a4acc3ee52bb65a3bb5839547b8fde41e26c3f72f4e870df6fc61a79633b6712", "MIT", "without restriction", "only for noncommercial use"),
    ("bsd3-darkriscv.txt", "3c44e0a14c097e8713e0796234c11bef79bd64a9dfc576c1eaf4a13c93638028", "BSD-3-Clause", "with or without\nmodification", "only without modification"),
    ("riscv-hls-epl-2.0.txt", "8c349f80764d0648e645f41ef23772a70c995a0924b5235f735f4a3d09df127c", "EPL-2.0", "Program may be made available", "Program may not be made available"),
)


@pytest.mark.parametrize("name,digest,identifier,clause,mutation", CASES)
def test_pinned_complete_document_accepts_and_rejects_changed_terms(
    tmp_path, name, digest, identifier, clause, mutation
):
    source = REFERENCES / name
    data = source.read_bytes()
    assert sha256(data).hexdigest() == digest
    text = data.decode("utf-8")
    assert _document_ids(source) == [identifier]
    assert text.count(clause) == 1

    document = tmp_path / "LICENSE"
    document.write_text(text, encoding="utf-8")
    result = discover_licenses(tmp_path, None)
    assert result["main_license"] == identifier
    assert result["license_status"] == "inferred"

    document.write_text(text.replace(clause, mutation), encoding="utf-8")
    assert _document_ids(document) == []
    changed = discover_licenses(tmp_path, None)
    assert changed["main_license"] is None
    assert changed["license_status"] == "unrecognized"


def test_nearer_unrecognized_component_blocks_darkriscv_root(tmp_path):
    (tmp_path / "LICENSE").write_bytes((REFERENCES / "bsd3-darkriscv.txt").read_bytes())
    (tmp_path / "rtl").mkdir()
    (tmp_path / "rtl" / "LICENSE").write_text("Different component terms", encoding="utf-8")
    (tmp_path / "rtl" / "core.v").write_text("module core; endmodule", encoding="utf-8")
    result = discover_licenses(tmp_path, None, fallback_sources={"source_files": ["rtl/core.v"]})
    assert result["main_license"] is None
    assert result["license_status"] == "unrecognized"


def test_unlicense_source_differs_from_spdx_only_at_informational_url():
    canonical = (REFERENCES / "spdx-Unlicense.txt").read_text(encoding="utf-8")
    assert sha256((REFERENCES / "spdx-Unlicense.txt").read_bytes()).hexdigest() == (
        "0bdebfeda07d45dada625ae1317c6f833186e798b171d0db640bcf32e92a8240"
    )
    source = (REFERENCES / "mr1-unlicense.txt").read_text(encoding="utf-8")
    assert " ".join(source.split()).replace("<http://unlicense.org>", "<http://unlicense.org/>") == " ".join(canonical.split())
    assert _document_ids(REFERENCES / "spdx-Unlicense.txt") == ["Unlicense"]


def test_nutshell_complete_mulan_text_and_project_notice(tmp_path):
    source = REFERENCES / "nutshell-mulanpsl-2.0.txt"
    assert sha256(source.read_bytes()).hexdigest() == (
        "a0cf0be66d636d29366981ffd632bf158edf409cd9f809b1d11ac6b80e052de3"
    )
    assert sha256((REFERENCES / "spdx-MulanPSL-2.0.txt").read_bytes()).hexdigest() == (
        "eb7a1d713eb919b146787629e22e4c975cb701f529a65d4d7e0fcd417558bf1c"
    )
    assert _document_ids(REFERENCES / "spdx-MulanPSL-2.0.txt") == ["MulanPSL-2.0"]
    assert _document_ids(source) == ["MulanPSL-2.0"]
    document = tmp_path / "LICENSE"
    text = source.read_text(encoding="utf-8")
    document.write_text(text, encoding="utf-8")
    assert discover_licenses(tmp_path, None)["main_license"] == "MulanPSL-2.0"
    for old, new in (
        ("royalty-free, non-exclusive, irrevocable copyright license",
         "royalty-bearing, non-exclusive, irrevocable copyright license"),
        ("NutShell is licensed under Mulan PSL v2.", "NutShell may use Mulan PSL v2."),
    ):
        assert text.count(old) >= 1
        document.write_text(text.replace(old, new, 1), encoding="utf-8")
        assert _document_ids(document) == []
        assert discover_licenses(tmp_path, None)["main_license"] is None


def test_riscv_hls_epl_differs_from_spdx_only_in_quote_and_dash_glyphs():
    canonical = (REFERENCES / "spdx-EPL-2.0.txt").read_bytes()
    assert sha256(canonical).hexdigest() == (
        "61616a4066701bc7888ad910de1633dbc55eb4d4d30d930feef55afb9492e33c"
    )
    source = (REFERENCES / "riscv-hls-epl-2.0.txt").read_text(encoding="utf-8")
    punctuation = str.maketrans({"“": '"', "”": '"', "‘": '"', "’": '"', "–": "-"})
    assert " ".join(canonical.decode("utf-8").translate(punctuation).split()) == " ".join(source.split())
    assert "Simply including a copy of this Agreement" in source
    assert "is not sufficient to license the Source Code under Secondary Licenses" in source
