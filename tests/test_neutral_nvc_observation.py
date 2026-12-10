"""Opt-in native NVC/VHPI observation of the accepted synthetic VHDL fixture.

Run with INSPECTOR_RUN_NVC_FIXTURE=1 and the Cocotb 2.1 environment on PATH.
The temporary Makefile is a feasibility projection, not neutral NVC routing.
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from cocotb_makefile_creator import create_neutral_cocotb_makefile
from neutral_input import load_inspector_inputs
from test_neutral_ghdl_observation import (
    DOCUMENT, OBSERVATION, SAMPLE_CORE, SOURCE_LIBRARIES, SOURCE_NAMES,
    SUPPORT_PKG, AUX_PKG, SUPPORT_FETCH_PKG, WRAPPER,
)


def _fixture(tmp_path):
    document = json.loads(json.dumps(DOCUMENT))
    document['tool_options']['simulation']['flags'] = {'nvc': ['--std=2008', '--relaxed']}
    document['design'] = {'family': 'sample', 'selected_values': {'RESET_START': 3}}
    (tmp_path / 'hdl3a.json').write_text(json.dumps(document), encoding='utf-8')
    core = SAMPLE_CORE.replace('  port (', '  generic (RESET_START : natural := 0);\n  port (', 1)
    core = core.replace('pc <= unsigned(FIRST_REQUEST_PC);', 'pc <= to_unsigned(RESET_START, ADDR_WIDTH);')
    wrapper = WRAPPER.replace('  port (', '  generic (RESET_START : natural := 0);\n  port (', 1)
    wrapper = wrapper.replace('    port (', '    generic (RESET_START : natural := 0);\n    port (', 1)
    wrapper = wrapper.replace('  u_core : component sample_core\n    port map (',
                              '  u_core : component sample_core\n    generic map (RESET_START => RESET_START)\n    port map (')
    for name, source in zip(SOURCE_NAMES, (SUPPORT_PKG, AUX_PKG, SUPPORT_FETCH_PKG, core)):
        (tmp_path / name).write_text(source, encoding='utf-8')
    wrappers = tmp_path / 'wrappers'
    wrappers.mkdir()
    native_wrapper = wrappers / 'hdl3a_wrapper.vhdl'
    native_wrapper.write_text(wrapper, encoding='utf-8')
    observation = OBSERVATION.replace('dut.core_pc.value == 0', 'dut.core_pc.value == 3')
    observation = observation.replace('ReadOnly, RisingEdge', 'ReadOnly, RisingEdge, Timer')
    observation = observation.replace('    # Reset holds the fetch engine idle',
                                      '    await Timer(1, unit="ns")\n\n    # Reset holds the fetch engine idle')
    observation = observation.replace('dut.mem_addr.value == 0', 'dut.mem_addr.value == 3')
    observation = observation.replace('dut.core_pc.value == 1', 'dut.core_pc.value == 4')
    observation = observation.replace('dut.mem_addr.value == 1', 'dut.mem_addr.value == 4')
    observation = observation.replace('dut.core_pc.value == 2', 'dut.core_pc.value == 5')
    (tmp_path / 'hdl3a_observation.py').write_text(observation, encoding='utf-8')
    return native_wrapper


def _load(tmp_path):
    return load_inspector_inputs(
        tmp_path / 'hdl3a.json', source_root=tmp_path, source_revision='abc123',
        frontend='nvc', frontend_version='1.23.1', defaults={'timeout_seconds': 30},
        catalog={'parameters': [{'name': 'RESET_START', 'type': 'int',
                                 'application': {'kind': 'vhdl_generic', 'target': 'RESET_START'}}]},
    )


def _require_native_wrapper(wrapper):
    if not wrapper.is_file():
        raise FileNotFoundError(f'native NVC projection requires a processorci_top wrapper: {wrapper}')


def test_native_nvc_fixture(tmp_path):
    if os.environ.get('INSPECTOR_RUN_NVC_FIXTURE') != '1':
        pytest.skip('set INSPECTOR_RUN_NVC_FIXTURE=1 for one native NVC build/run')
    required = {name: shutil.which(name) for name in ('make', 'cocotb-config', 'nvc')}
    if not all(required.values()):
        pytest.skip('make, cocotb-config and nvc required')
    wrapper = _fixture(tmp_path)
    inputs = _load(tmp_path)
    job = inputs.raw
    assert job['rtl_files'] == SOURCE_NAMES
    assert [job['vhdl_libraries'].get(name, 'work') for name in SOURCE_NAMES] == SOURCE_LIBRARIES
    assert job['tool_options']['flags'] == ['--std=2008', '--relaxed']
    assert job['design']['vhdl_generics'] == {'RESET_START': '3'}

    # Routing fails before creating output, including when the wrapper is missing.
    with pytest.raises(ValueError, match='unsupported neutral Inspector frontend: nvc'):
        create_neutral_cocotb_makefile(
            inputs, str(wrapper.parent), str(tmp_path / 'output'), str(tmp_path), False,
            frontend_path=required['nvc'],
        )
    assert not (tmp_path / 'output').exists()
    missing = wrapper.with_name(wrapper.name + '.missing')
    wrapper.rename(missing)
    with pytest.raises(FileNotFoundError, match='requires a processorci_top wrapper'):
        _require_native_wrapper(wrapper)
    assert not (tmp_path / 'Makefile').exists()
    missing.rename(wrapper)
    _require_native_wrapper(wrapper)

    log = tmp_path / 'argv.jsonl'
    selected = required['nvc']
    executable = tmp_path / 'selected_nvc'
    executable.write_text(
        f'#!{sys.executable}\nimport json, os, sys\n'
        f'with open({str(log)!r}, "a", encoding="utf-8") as entries:\n'
        '    entries.write(json.dumps(sys.argv[1:]) + "\\n")\n'
        f'os.execv({selected!r}, [{selected!r}, *sys.argv[1:]])\n', encoding='utf-8',
    )
    executable.chmod(0o755)
    sources = [tmp_path / name for name in job['rtl_files']]
    lines = [
        'SIM := nvc', f'override CMD := {executable}', 'TOPLEVEL_LANG := vhdl',
        'COCOTB_TOPLEVEL := processorci_top', 'COCOTB_TEST_MODULES := hdl3a_observation',
        'TOPLEVEL_LIBRARY := work', f'VHDL_SOURCES := {wrapper}',
        'EXTRA_ARGS := --std=2008', 'COMPILE_ARGS := --relaxed',
        'SIM_ARGS := -gRESET_START=3', 'SIM_BUILD := sim_build',
        'CUSTOM_COMPILE_DEPS += ordered_sources',
        'include $(shell cocotb-config --makefiles)/Makefile.sim',
        f'override CMD := {executable}',
        'ordered_sources: | $(SIM_BUILD)',
    ]
    for source, library in zip(sources, SOURCE_LIBRARIES):
        lines.append(
            f'\t$(CMD) $(EXTRA_ARGS) --work={library}:$(SIM_BUILD)/{library} '
            f'-L $(SIM_BUILD) -a {source} --preserve-case $(COMPILE_ARGS)'
        )
    (tmp_path / 'Makefile').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    results = tmp_path / 'cocotb.xml'
    completed = subprocess.run(
        ['make', '-j1', '-f', 'Makefile', 'regression', f'COCOTB_RESULTS_FILE={results}'],
        cwd=tmp_path, env={**os.environ, 'PYTHONPATH': str(tmp_path)},
        text=True, capture_output=True, timeout=120, check=False,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr
    argv = [json.loads(line) for line in log.read_text(encoding='utf-8').splitlines()]
    analysed = [command for command in argv if '-a' in command]
    assert [command[command.index('-a') + 1] for command in analysed] == [
        *(str(source) for source in sources), str(wrapper),
    ]
    assert [next(arg for arg in command if arg.startswith('--work=')) for command in analysed] == [
        *(f'--work={library}:sim_build/{library}' for library in SOURCE_LIBRARIES),
        '--work=work:sim_build/work',
    ]
    assert all(command[0] == '--std=2008' for command in analysed)
    assert all('--relaxed' in command for command in analysed)
    invocation = next(command for command in argv if '-e' in command)
    assert invocation.index('-e') < invocation.index('-gRESET_START=3') < invocation.index('-r')
    assert invocation.index('-r') < invocation.index('--load')
    suite = ElementTree.parse(results).getroot().find('testsuite')
    assert suite is not None
    assert (suite.get('tests'), suite.get('failures'), suite.get('errors'), suite.get('skipped')) == ('1', '0', '0', '0')
    assert suite.find('testcase').get('name') == 'observe_clock_reset_and_fetch'
