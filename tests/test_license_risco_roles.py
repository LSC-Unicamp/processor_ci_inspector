"""Exact three-document hardware, software and documentation role fixtures."""

from gzip import decompress
from hashlib import sha256
from pathlib import Path

import pytest

from src.hdl_discovery import discover_source_hdl
from src.license_discovery import discover_licenses


FIXTURES = Path(__file__).resolve().parent / "fixtures/license_risco_roles"
REFERENCES = Path(__file__).resolve().parents[1] / "src/license_local_reference"
CERN_SHA = "548ac8343222ee991a06eeabfee0a1010a9bb229343c061819a319f98743090f"
CC_SHA = "0eb022222f7a20fabfcb24943180ba034f9ae66ac59fb0699d97f6703e049a8e"
LOCAL = "LicenseRef-Risco-Project-CERN-Text"
PROFILES = (
    ("Baby-Risco-5", "src/core/core.v", "Core", 6,
     "904759378bad179456f24cfddca0b537a58a06ec09114cbf3bdac72818371092",
     "4666053430ea3a208f0010c96c406236490fb71643fbcd13ad35be2df2705394", None),
    ("Risco-5", "src/core/core.v", "Core", 10,
     "904759378bad179456f24cfddca0b537a58a06ec09114cbf3bdac72818371092",
     "20d2bd86f7fffc4fa9168655e78106da0826460d1dd18581dd3a0393df26ab7e",
     "6488f75a831c57dd56b06f47079d9c8e9d07962b6e8ea54b6a236609817fedc2"),
    ("Grande-Risco-5", "rtl/core/core.sv", "Core", 17,
     "c58649e6342303b635cefe18d8d2d396da5f11d72da1437020784d42d30ce098",
     "c81505e790bf77675c7e9832bf578e831a3481447b98d67de3dfadc95039a7ed",
     "56b272c68a58d1910b3e3c6c4781a501c97a3c192b464d87f81806be91eebea7"),
    ("Grande-Risco-5", "rtl/core/Grande_Risco5.sv", "Grande_Risco5", 21,
     "c58649e6342303b635cefe18d8d2d396da5f11d72da1437020784d42d30ce098",
     "c81505e790bf77675c7e9832bf578e831a3481447b98d67de3dfadc95039a7ed",
     "56b272c68a58d1910b3e3c6c4781a501c97a3c192b464d87f81806be91eebea7"),
)


def _fixture(name, digest):
    data = decompress((FIXTURES / name).read_bytes())
    assert sha256(data).hexdigest() == digest
    return data


def _job(root, profile):
    family, top, module, count, mit_sha, readme_sha, pt_sha = profile
    root.mkdir(parents=True, exist_ok=True)
    cern = decompress((REFERENCES / "risco-cern-project-license.txt.gz").read_bytes())
    assert sha256(cern).hexdigest() == CERN_SHA
    (root / "LICENSE").write_bytes(cern)
    mit_family = "Grande-Risco-5" if family == "Grande-Risco-5" else "Baby-Risco-5"
    (root / "LICENSE-MIT").write_bytes(_fixture(f"{mit_family}-LICENSE-MIT.gz", mit_sha))
    (root / "LICENSE-CC").write_bytes(_fixture("Baby-Risco-5-LICENSE-CC.gz", CC_SHA))
    (root / "README.md").write_bytes(_fixture(f"{family}-README.md.gz", readme_sha))
    if pt_sha:
        (root / "README_pt.md").write_bytes(_fixture(f"{family}-README_pt.md.gz", pt_sha))
    prefix = top.rsplit("/", 1)[0]
    extension = Path(top).suffix
    paths = [top] + [f"{prefix}/helper_{index}{extension}" for index in range(count - 1)]
    for path in paths:
        source = root / path
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_text(f"module {module if path == top else 'helper'}; endmodule\n",
                          encoding="utf-8")
    hdl = discover_source_hdl(root, top=module, sources=paths, overrides={},
                              original_sources=None, generated=False)
    assert hdl["hdl_evidence"]["paths"] == [top]
    return hdl, {"rtl_files": paths}


@pytest.mark.parametrize("profile", PROFILES, ids=lambda p: p[0] + "-" + p[2])
def test_exact_readme_roles_select_hardware_text(profile, tmp_path):
    hdl, sources = _job(tmp_path, profile)
    result = discover_licenses(tmp_path, None, hdl, fallback_sources=sources)
    assert result["main_license"] == LOCAL
    assert result["license_status"] == "inferred"
    assert result["license_evidence"]["method"] == "pinned_project_role_notice"
    assert result["license_evidence"]["paths"] == ["LICENSE"]
    assert result["license_evidence"]["role_assignments"]["software"]["declared_identifier"] == "MIT"
    assert result["license_evidence"]["role_assignments"]["documentation"]["declared_identifier"] == "CC-BY-SA-4.0"
    assert {"MIT", "CC-BY-SA-4.0"} <= set(result["other_licenses"])


@pytest.mark.parametrize("path", ["LICENSE", "LICENSE-MIT", "LICENSE-CC", "README.md"])
def test_changed_role_document_fails_closed(path, tmp_path):
    hdl, sources = _job(tmp_path, PROFILES[0])
    file = tmp_path / path
    file.write_bytes(file.read_bytes() + b"\nAdditional use restriction.\n")
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] != LOCAL


def test_changed_secondary_notice_peer_document_or_source_scope_fails_closed(tmp_path):
    hdl, sources = _job(tmp_path, PROFILES[1])
    portuguese = tmp_path / "README_pt.md"
    portuguese.write_bytes(portuguese.read_bytes() + b"\nDifferent terms.\n")
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] != LOCAL
    _job(tmp_path, PROFILES[1])
    (tmp_path / "LICENCE").write_text("Peer terms", encoding="utf-8")
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] != LOCAL
    (tmp_path / "LICENCE").unlink()
    sources["rtl_files"][-1] = "software/unrelated.v"
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] != LOCAL


def test_invalid_top_declaration_blocks_project_role(tmp_path):
    hdl, sources = _job(tmp_path, PROFILES[0])
    top = tmp_path / hdl["hdl_evidence"]["paths"][0]
    top.write_text("// SPDX-License-Identifier: not-a-license\nmodule Core; endmodule\n",
                   encoding="utf-8")
    result = discover_licenses(tmp_path, None, hdl, fallback_sources=sources)
    assert result["main_license"] is None
    assert result["license_status"] == "ambiguous"


def test_changed_cern_grant_and_duplicate_top_fail_closed(tmp_path):
    hdl, sources = _job(tmp_path, PROFILES[0])
    document = tmp_path / "LICENSE"
    original = document.read_bytes()
    assert b"3.1 You may copy and Convey" in original
    document.write_bytes(original.replace(b"3.1 You may copy and Convey",
                                          b"3.1 You may not copy and Convey", 1))
    assert discover_licenses(tmp_path, None, hdl, fallback_sources=sources)["main_license"] != LOCAL
    document.write_bytes(original)
    helper = tmp_path / sources["rtl_files"][1]
    helper.write_text("module Core; endmodule\n", encoding="utf-8")
    ambiguous = discover_source_hdl(tmp_path, top="Core", sources=sources["rtl_files"],
                                    overrides={}, original_sources=None, generated=False)
    assert ambiguous["hdl_evidence"]["reason"] == "top_ambiguous"
    assert discover_licenses(tmp_path, None, ambiguous, fallback_sources=sources)["main_license"] != LOCAL
