"""Complete, locally defined custom terms must remain exact and scoped."""

from hashlib import sha256
from gzip import decompress
from pathlib import Path

import pytest

from src.license_discovery import _document_ids, discover_licenses


REFERENCES = Path(__file__).resolve().parents[1] / "src/license_local_reference"
CASES = (
    ("ORCA", "LicenseRef-VectorBlox-ORCA", "LICENSE.txt", "orca-license.txt.gz",
     "5a0b85689fe2cf576bebafc18bcba4f8b1a19d61aff1bd84785f7db8a7a12401",
     "ip/orca/hdl/orca.vhd", None, "governed in all respects", "not governed"),
    ("RV12", "LicenseRef-RoaLogic-NonCommercial", "LICENSE.md", "rv12-license.md.gz",
     "46affa5896f09407e9c175d375da96ce4b7ca2c504a63a316087a3077eebd478",
     "rtl/verilog/core/riscv_core.sv", "rv12-readme.md.gz",
     "NON-COMMERCIAL USE", "UNRESTRICTED COMMERCIAL USE"),
    ("simodense", "LicenseRef-Simodense-1.0", "LICENSE.md", "simodense-license.md.gz",
     "036205c5a52dfc32952f6db40c74972981879c1628f39379a471ba42086b48ea",
     "FPGA_Implementation_AXI_peripheral/system.v", "simodense-readme.md.gz",
     "It cannot be used for commercial purposes", "It can be used for commercial purposes"),
)


def _case(tmp_path, entry):
    _, identifier, document_name, reference_name, digest, top, readme_name, _, _ = entry
    body = decompress((REFERENCES / reference_name).read_bytes())
    assert sha256(body).hexdigest() == digest
    (tmp_path / document_name).write_bytes(body)
    if readme_name:
        (tmp_path / "README.md").write_bytes(decompress((REFERENCES / readme_name).read_bytes()))
    source = tmp_path / top
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_text("entity orca is end;" if top.endswith(".vhd") else "module core; endmodule\n",
                      encoding="utf-8")
    hdl = None if identifier == "LicenseRef-Simodense-1.0" else {
        "hdl_status": "detected", "hdl_evidence": {
            "method": "top_declaration", "paths": [top]}}
    inputs = {"rtl_files": [top]}
    return document_name, hdl, inputs, top


@pytest.mark.parametrize("entry", CASES, ids=[case[0] for case in CASES])
def test_exact_local_reference_has_definition_and_scoped_main(tmp_path, entry):
    document, hdl, sources, _ = _case(tmp_path, entry)
    result = discover_licenses(tmp_path, None, hdl, fallback_sources=sources)
    assert _document_ids(tmp_path / document) == [entry[1]]
    assert result["main_license"] == entry[1]
    assert result["license_status"] == "inferred"
    assert result["license_evidence"]["method"] == "exact_local_license_document"
    assert result["license_evidence"]["local_references"] == [{
        "identifier": entry[1], "text_sha256": entry[4],
        "reference_file": f"src/license_local_reference/{entry[3]}",
        "paths": [document],
    }]


@pytest.mark.parametrize("entry", CASES, ids=[case[0] for case in CASES])
def test_changed_custom_terms_and_peer_document_fail_closed(tmp_path, entry):
    document, hdl, sources, _ = _case(tmp_path, entry)
    path = tmp_path / document
    text = path.read_text(encoding="utf-8")
    assert entry[7] in text
    path.write_text(text.replace(entry[7], entry[8], 1), encoding="utf-8")
    assert _document_ids(path) == []
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] is None
    path.write_bytes(decompress((REFERENCES / entry[3]).read_bytes()))
    (tmp_path / "COPYING").write_text("Additional project terms", encoding="utf-8")
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] is None


@pytest.mark.parametrize("entry", CASES, ids=[case[0] for case in CASES])
def test_nearer_component_terms_block_local_reference(tmp_path, entry):
    _, hdl, sources, top = _case(tmp_path, entry)
    (tmp_path / top).parent.joinpath("LICENSE").write_text("Different component terms",
                                                       encoding="utf-8")
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] is None


@pytest.mark.parametrize("entry", CASES[1:], ids=[case[0] for case in CASES[1:]])
def test_changed_applicability_readme_blocks_custom_main(tmp_path, entry):
    _, hdl, sources, _ = _case(tmp_path, entry)
    readme = tmp_path / "README.md"
    readme.write_bytes(readme.read_bytes() + b"\nDifferent license for this processor.\n")
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] is None


def test_simodense_benchmark_scope_is_excluded(tmp_path):
    entry = CASES[2]
    _case(tmp_path, entry)
    benchmark = tmp_path / "Benchmarks/example.v"
    benchmark.parent.mkdir()
    benchmark.write_text("module example; endmodule", encoding="utf-8")
    result = discover_licenses(tmp_path, None,
                               fallback_sources={"rtl_files": ["Benchmarks/example.v"]})
    assert result["main_license"] is None


def test_unregistered_local_spdx_tag_does_not_override_custom_document(tmp_path):
    entry = CASES[1]
    _, hdl, sources, top = _case(tmp_path, entry)
    (tmp_path / top).write_text("// SPDX-License-Identifier: LicenseRef-RoaLogic-NonCommercial\n"
                                "module core; endmodule\n", encoding="utf-8")
    result = discover_licenses(tmp_path, None, hdl, fallback_sources=sources)
    assert result["main_license"] is None
    assert result["license_status"] == "ambiguous"
