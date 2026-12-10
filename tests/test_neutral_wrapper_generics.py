"""Typed wrapper-local selections on the neutral VHDL Makefile path."""

import hashlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from cocotb_makefile_creator import create_neutral_cocotb_makefile
from neutral_input import load_inspector_inputs
from test_neutral_makefile import _document, _run, _wrapper


def _fixture(tmp_path, frontend='ghdl', selections=None):
    document = {
        'kind': 'core-config', 'schema_version': '1.2.0',
        'config_key': 'sample', 'name': 'Sample', 'folder': 'sample',
        'repository': 'https://example.invalid/sample', 'source_revision': 'abc123',
        'source_sets': {'files': ['core.vhd']}, 'elaboration': {'top': 'core'},
        'integration': {'wrapper': {'vhdl_generics': selections or {}}},
    }
    config = tmp_path / 'sample.json'
    config.write_text(json.dumps(document), encoding='utf-8')
    (tmp_path / 'core.vhd').write_text('entity core is end; architecture rtl of core is begin end;\n', encoding='utf-8')
    wrappers = tmp_path / 'wrappers'
    wrappers.mkdir()
    wrapper = wrappers / 'sample.vhd'
    wrapper.write_text(
        'entity processorci_top is\n'
        '  generic (ENABLE : boolean := false; COUNT : integer := 0);\n'
        'end entity processorci_top;\n'
        'architecture rtl of processorci_top is begin\n'
        '  cpu : entity work.core;\n'
        'end architecture;\n', encoding='utf-8',
    )
    inputs = load_inspector_inputs(
        config, source_root=tmp_path, source_revision='abc123', frontend=frontend,
        frontend_version='6.0' if frontend == 'ghdl' else '1.23.1', defaults={},
    )
    return document, config, wrapper, inputs


def _make(tmp_path, wrapper, inputs):
    return Path(create_neutral_cocotb_makefile(
        inputs, str(wrapper.parent), str(tmp_path / 'output'), str(tmp_path), False,
        frontend_path=sys.executable, makefile_path=tmp_path / 'selected.mk',
    ))


@pytest.mark.parametrize('frontend', ['ghdl', 'nvc'])
@pytest.mark.parametrize('enabled,count', [(True, 7), (False, -2)])
def test_typed_selection_and_wrapper_hash(tmp_path, frontend, enabled, count):
    _, _, wrapper, inputs = _fixture(tmp_path, frontend, {'ENABLE': enabled, 'COUNT': count})
    assert inputs.raw['integration_wrapper_vhdl_generics'] == {'ENABLE': enabled, 'COUNT': count}
    result = _make(tmp_path, wrapper, inputs).read_text(encoding='utf-8')
    digest = hashlib.sha256(wrapper.read_bytes()).hexdigest()
    assert f'# PROCESSOR_CI_WRAPPER_SHA256 {digest}\n' in result
    assert f'override SIM_ARGS += -gENABLE={str(enabled).lower()} -gCOUNT={count}\n' in result
    assert f'override CMD := {sys.executable}' in result


@pytest.mark.parametrize('replacement', [
    'generic (COUNT : integer := 0)',
    'generic (ENABLE : integer := 0; COUNT : integer := 0)',
    'generic (ENABLE : boolean := false; enable : boolean := true; COUNT : integer := 0)',
])
def test_missing_wrong_type_or_duplicate_fail_before_write(tmp_path, replacement):
    _, _, wrapper, inputs = _fixture(tmp_path, selections={'ENABLE': True})
    wrapper.write_text(wrapper.read_text(encoding='utf-8').replace(
        'generic (ENABLE : boolean := false; COUNT : integer := 0)', replacement),
        encoding='utf-8')
    with pytest.raises(ValueError, match='matching typed declaration'):
        _make(tmp_path, wrapper, inputs)
    assert not (tmp_path / 'selected.mk').exists()
    assert not (tmp_path / 'output').exists()


def test_changed_selected_artifact_fails_closed(tmp_path):
    _, _, wrapper, inputs = _fixture(tmp_path, selections={'ENABLE': True})
    wrapper.write_text(wrapper.read_text(encoding='utf-8').replace('ENABLE', 'OTHER'), encoding='utf-8')
    with pytest.raises(ValueError, match='matching typed declaration'):
        _make(tmp_path, wrapper, inputs)
    assert not (tmp_path / 'selected.mk').exists()


def test_v11_and_v12_without_selection_are_byte_identical(tmp_path):
    document, config, wrapper, inputs = _fixture(tmp_path)
    baseline = _make(tmp_path, wrapper, inputs).read_bytes()
    assert b'PROCESSOR_CI_WRAPPER_SHA256' not in baseline
    document['schema_version'] = '1.1.0'
    del document['integration']
    config.write_text(json.dumps(document), encoding='utf-8')
    legacy = load_inspector_inputs(
        config, source_root=tmp_path, source_revision='abc123', frontend='ghdl',
        frontend_version='6.0', defaults={},
    )
    assert _make(tmp_path, wrapper, legacy).read_bytes() == baseline


@pytest.mark.parametrize('frontend', ['ghdl', 'nvc'])
def test_selected_frontend_receives_wrapper_generic_on_actual_argv(tmp_path, frontend):
    document = _document(frontend)
    document['schema_version'] = '1.2.0'
    document['integration'] = {'wrapper': {'vhdl_generics': {'ENABLE': True}}}
    (tmp_path / 'core.vhd').write_text(
        'entity core is end; architecture rtl of core is begin end;\n', encoding='utf-8')
    wrapper = _wrapper(tmp_path, frontend)
    wrapper.write_text(wrapper.read_text(encoding='utf-8').replace(
        'entity processorci_top is port',
        'entity processorci_top is generic (ENABLE : boolean := false); port',
    ).replace(
        'architecture rtl of processorci_top is begin',
        'architecture rtl of processorci_top is begin\n'
        '  assert ENABLE report "wrapper generic was not applied" severity failure;',
    ), encoding='utf-8')
    invocations = _run(tmp_path, document, frontend, wrapper)
    stage = '-r' if frontend == 'ghdl' else '-e'
    run = next(argv for argv in invocations if stage in argv)
    assert '-gENABLE=true' in run
