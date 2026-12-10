"""Finite, offline hardware-license identifier corpus at SPDX v3.27.0."""

import base64
import hashlib
import json
import zlib
from pathlib import Path

import pytest
from license_expression import ExpressionError, get_spdx_licensing

from src.hdl_discovery import discover_direct_hdl
from src.license_discovery import _document_ids, discover_licenses
from src.license_headers import SourceHeader, read_source_header
from src.neutral_input import load_inspector_inputs

REFERENCES = Path(__file__).resolve().parents[1] / "src" / "license_text_reference"
OFFICIAL = (
    ("SHL-0.5", "e6e27c5b0e01fadc487f39caa237935b7365891bde56b6962188846f1eec6ad2"),
    ("SHL-0.51", "3a8703a66bc3ac9a0c001549499b2528b01bc0e5a12c6fd968f7551e5b320448"),
    ("CERN-OHL-1.1", "6d1ef4fa73531fc09cb7e8dbe6d0f11dee648d3d219182f33bfd8eec9dc15f8f"),
    ("CERN-OHL-1.2", "e5d8c837f87ce76c91e5595e71e55e6f25595fb406617563dfe15453ec5e97c3"),
    ("CERN-OHL-P-2.0", "eeecc593866fa1c3b80189c7e3dc0ceb77740557fa92f81771f891cc54c579cb"),
    ("CERN-OHL-W-2.0", "c1432111d0aeefc9d1ced8105d2d4ed07d5dcb1fd43abb5d4616c4f9ef96e08f"),
    ("CERN-OHL-S-2.0", "d6475a84171f0cf7ff52667dea714df268fc65cea42f0bf328b0b70d4cd0ebab"),
    ("TAPR-OHL-1.0", "b388f10f05822629ebd5c9b0779d3043d1a94e7e88ce7bb6b2cf6a098dc012ba"),
)

# Complete exception texts from the same pinned SPDX commit; zlib/base64 keeps
# this test fixture small while SHA-256 below verifies the original bytes.
EXCEPTION_TEXTS = {
    "SHL-2.0": (
        "eNp9Vstu3DYU3c9XEOjGA8jj2EvvDCdNAgRtUBstuuSQVyPGFCmQlMfa+TNaoP05f0nPJSmPJuMG"
        "MOARyfs659xL/iTuvNUUBqnFJxn0XgYSX4wip0j8TiEa78TV5t1qdd+ZKGzdOUsdiZfnf+rJl+d/"
        "18IPFGSiKCT+xD7IQQY/Ov1qlLxgs5tBqq4GiUdBXt0eH8neJRztgnQpsp8//Zh9BbPrUmzyrukH"
        "HxGe1/3Wmp1M8IvNSEn4MQnj3op/tu+M6oSSTmxJtDnjjgJdiy6l4friQubzGx92F7bYxIsvn28/"
        "/HL34RxJrxuxN6nLrltvrd8btxP0lHCS42/E5yT6MSZ2Hwg4Iw/l3bfRKU7wYH2c2EbcUTlwCUu4"
        "Fb3XpjWoUFNrnMnVvV1UASRW+6tqH2iwUsG+bkTs+PbN0IxvLyf4SWLyYwC5bNEI1XmAnKlELQlx"
        "JvGHDw9wbklG0gL4UYBTqGWGGII42T7lIXUjytk5HxhAae0hz30wCXjWOsglA3/TesOhdcbAJAly"
        "+Kc2CipEotLtUGvw/ZsAbSEI1no1MI+UMXM+cXGgKskHRDQOX1IpyCILCN9olkApi2uzWl1uxD38"
        "Lin5sd44aGVSMzJFM/F6tbr1w5QFnVEN1EKFtW9env9S8+7L898sWoLvANkOuXSG1gdOf424yo4a"
        "tcPqt9wg2URW4eBkxnG94ZAuBQMsWCfSRn8w5hzwH4Q0nOaeQIgsy3smHMqRY+p8iJ0Z4Oo9BfNY"
        "gGRBAIaOOWRAq89sx/0J3QTqJfAJ9Mjtv7UTUMO8kFuLLgJnDVfTE9OM+eEexBm+tyBLbCfhZE9r"
        "PjB0UwR7FofQUQ5yYbCwkWmqA+nQYHm1zS1QdZ+ly7yfZM/okm9R2K/bb+y49aGvNfWEYcFA5LVA"
        "cbSJNcuJY5Olx1mhRaSLfCaLhfPKK7Z+AkBM3zEoKo586Qs5DDZL8q0zKG8uGg2Kcoy0TQWYU2BZ"
        "M+TW9CaBaZxXvh+MZX2UQpTX0P+OXEZHC+3V2KOnZOnwAlRMGLVmkUQ3Xw5FE0v0Z8eMI2h4LAM9"
        "z2mfRdqTNlKkaaC4zDXTkfdSqQ6aGTGKobLtlIjzxPmfv368AfMp8sDpsdD70Wqe+SHtZ/oi9Qah"
        "9agSo+gHj7ti6HhYnvUyPhTpseJLQ2QKo1CLjtOZ0QjcrAzlYlnkWqsuy6/dF2hnIooozTe6w/e6"
        "+b+cppLRut5dObKWSW4xHue1M6aRnubgXwGQq0fvg9TonVrNUhoLbTKHQx4gnFrebbmf5AO7K9NH"
        "zdfjD8UTS4CiGUe8F/nC3XroQViJy4E/b2/eixYiw88jOVX7ZtZGa3ZjKDv5+GZVOvB48iw0djpq"
        "cN1W9DE/vmufIrdFwwKiq434yO8G9lKfK7x4Ke7Gcq4+S1iLcc5T11Gex8ThJmsEYZaL16mJkDwm"
        "MJKOnyZSYPQMlEZuTpRg9d5kAL07z7RGDBr+PMesCDv8DH6SNk3nbSB8GfD26FWehvXNsbg4q4QR"
        "Czd68BAYTED3wO15Msh82zDxzIGWQ2rYSJoAixGPJIXRqU3Ew2BarCB7Rg8aziuHJwWOlsrpeHzm"
        "vj0JfSDIH7FSXHluOKCbJwE/EIouKh3FNXy0y5q1KVc0PSGRzeo//NXnWA=="
    ),
    "SHL-2.1": (
        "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"
        "8kKwQgNcf9Fp6K5pbX+D94IeR6eDcCbJ/9EqPfk="
    ),
}
EXCEPTION_DIGESTS = {
    "SHL-2.0": "0d4bb5faca4b9bb1b22a56369bc7f3380a8ee5a2d228f0ebcd2fe95d8b10a62f",
    "SHL-2.1": "6fa7fc99563ae8b86d910c33820be9af08052b7c527bd61d5661b0c2cbd623e9",
}


def _text(identifier):
    return (REFERENCES / f"spdx-{identifier}.txt").read_bytes()


def _document(tmp_path, data):
    path = tmp_path / "LICENSE"
    path.write_bytes(data)
    return path


@pytest.mark.parametrize(("identifier", "digest"), OFFICIAL)
def test_official_full_document_resolves_exact_id(tmp_path, identifier, digest):
    data = _text(identifier)
    assert hashlib.sha256(data).hexdigest() == digest
    assert _document_ids(_document(tmp_path, data)) == [identifier]
    result = discover_licenses(tmp_path, None)
    assert result["main_license"] == identifier
    assert result["other_licenses"] == []
    assert result["license_status"] == "inferred"


@pytest.mark.parametrize("identifier", [identifier for identifier, _ in OFFICIAL])
def test_explicit_hardware_header_preserves_exact_id(tmp_path, identifier):
    source = tmp_path / "core.sv"
    source.write_text(f"// SPDX-License-Identifier: {identifier}\nmodule core; endmodule\n")
    assert read_source_header(tmp_path, source.name) == SourceHeader((identifier,))
    assert str(get_spdx_licensing().parse(identifier, validate=True, strict=True)) == identifier


@pytest.mark.parametrize("exception", ["SHL-2.0", "SHL-2.1"])
def test_exceptions_require_a_declared_base_license(tmp_path, exception):
    expression = f"Apache-2.0 WITH {exception}"
    source = tmp_path / "core.sv"
    source.write_text(f"// SPDX-License-Identifier: {expression}\nmodule core; endmodule\n")
    assert read_source_header(tmp_path, source.name) == SourceHeader((expression,))
    assert str(get_spdx_licensing().parse(expression, validate=True, strict=True)) == expression
    raw = zlib.decompress(base64.b64decode(EXCEPTION_TEXTS[exception]))
    assert hashlib.sha256(raw).hexdigest() == EXCEPTION_DIGESTS[exception]
    assert _document_ids(_document(tmp_path, raw)) == []
    source.unlink()  # Discover the exception text by itself.
    result = discover_licenses(tmp_path, None)
    assert result["main_license"] is None
    assert result["other_licenses"] == []
    with pytest.raises(ExpressionError):
        get_spdx_licensing().parse(exception, validate=True, strict=True)


def test_unversioned_tapr_declaration_is_unresolved(tmp_path):
    source = tmp_path / "core.sv"
    source.write_text("// SPDX-License-Identifier: TAPR-OHL\nmodule core; endmodule\n")
    assert read_source_header(tmp_path, source.name) == SourceHeader(invalid=True)
    with pytest.raises(ExpressionError):
        get_spdx_licensing().parse("TAPR-OHL", validate=True, strict=True)
    assert discover_licenses(tmp_path, None)["main_license"] is None


@pytest.mark.parametrize(("identifier", "old", "new"), [
    ("SHL-0.5", "perpetual", "revocable"),
    ("SHL-0.51", "perpetual", "revocable"),
    ("CERN-OHL-1.1", "without limitation in time", "only for noncommercial use"),
    ("CERN-OHL-1.2", "without limitation in time", "only for noncommercial use"),
    ("CERN-OHL-P-2.0", "perpetual", "revocable"),
    ("CERN-OHL-W-2.0", "perpetual", "revocable"),
    ("CERN-OHL-S-2.0", "perpetual", "revocable"),
    ("TAPR-OHL-1.0", "any legal purpose without limitation", "noncommercial purposes only"),
])
def test_changed_grant_and_added_restriction_remain_unresolved(tmp_path, identifier, old, new):
    text = _text(identifier).decode("utf-8")
    assert old in text
    for altered in (text.replace(old, new, 1), text + "\nNo commercial use is permitted.\n"):
        assert _document_ids(_document(tmp_path, altered.encode())) == []
        result = discover_licenses(tmp_path, None)
        assert result["main_license"] is None
        assert result["license_status"] == "unrecognized"
        assert result["license_evidence"]["unrecognized_paths"] == ["LICENSE"]


def test_configured_top_expression_and_unrelated_dependency_document(tmp_path):
    root = tmp_path / "checkout"
    (root / "rtl").mkdir(parents=True)
    (root / "rtl" / "cpu.sv").write_text(
        "// SPDX-License-Identifier: Apache-2.0 WITH SHL-2.1\nmodule cpu; endmodule\n"
    )
    (root / "vendor" / "ip").mkdir(parents=True)
    (root / "vendor" / "ip" / "LICENSE").write_bytes(_text("TAPR-OHL-1.0"))
    config = tmp_path / "sample.json"
    config.write_text(json.dumps({
        "kind": "core-config", "schema_version": "1.1.0", "config_key": "sample",
        "name": "Sample", "folder": "sample", "repository": "https://example.invalid/sample",
        "source_revision": "abc123", "source_sets": {"files": ["rtl/cpu.sv"]},
        "elaboration": {"top": "cpu"},
    }))
    inputs = load_inspector_inputs(
        config, source_root=root, source_revision="abc123", frontend="verilator",
        frontend_version="5.054", defaults={},
    )
    hdl = discover_direct_hdl(inputs, root)
    assert hdl["hdl_status"] == "detected"
    result = discover_licenses(root, inputs, hdl)
    assert result["main_license"] == "Apache-2.0 WITH SHL-2.1"
    assert result["license_status"] == "detected"
    assert result["other_licenses"] == ["TAPR-OHL-1.0"]
    evidence = result["license_evidence"]
    assert evidence["paths"] == ["rtl/cpu.sv"]
    assert evidence["scope_basis"] == "top_declaration"
    assert evidence["scan_complete"]
