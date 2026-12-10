"""Simulation arguments observed at the chosen frontend executable."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from cocotb_makefile_creator import create_neutral_cocotb_makefile
from hdl_discovery import discover_source_hdl
from neutral_input import load_inspector_inputs


def _document(frontend):
    suffix = 'sv' if frontend == 'verilator' else 'vhd'
    return {
        'kind': 'core-config', 'schema_version': '1.1.0',
        'config_key': 'sample', 'name': 'Sample', 'folder': 'sample',
        'repository': 'https://example.invalid/sample', 'source_revision': 'abc123',
        'source_sets': {'files': [f'core.{suffix}']},
        'elaboration': {'top': 'core'},
    }


def _load(tmp_path, document, frontend):
    configuration = tmp_path / 'sample.json'
    configuration.write_text(json.dumps(document), encoding='utf-8')
    return load_inspector_inputs(
        configuration, source_root=tmp_path, source_revision='abc123',
        frontend=frontend, frontend_version='test-version', defaults={'timeout_seconds': 10},
    )


def _wrapper(tmp_path, frontend):
    wrappers = tmp_path / 'wrappers'
    wrappers.mkdir()
    if frontend == 'verilator':
        internal = wrappers / 'internal'
        internal.mkdir()
        for name in ('ahblite_to_wishbone', 'axi4lite_to_wishbone', 'axi4_to_wishbone'):
            (internal / f'{name}.sv').write_text(f'module {name}; endmodule\n', encoding='utf-8')
        (internal / 'memory.hex').write_text('00000013\n', encoding='utf-8')
        wrapper = wrappers / 'sample_wrapper.sv'
        wrapper.write_text('module processorci_top(input logic sys_clk); core cpu(); endmodule\n',
                           encoding='utf-8')
    else:
        wrapper = wrappers / 'sample_wrapper.vhdl'
        wrapper.write_text(
            'library ieee; use ieee.std_logic_1164.all;\n'
            'entity processorci_top is port (sys_clk : in std_logic); end;\n'
            'architecture rtl of processorci_top is begin\n'
            '  cpu : entity work.core;\n'
            'end architecture;\n', encoding='utf-8',
        )
    return wrapper


def _run(tmp_path, document, frontend, wrapper):
    required = {name: shutil.which(name) for name in ('make', 'cocotb-config', frontend)}
    if not all(required.values()):
        pytest.skip(f'make, cocotb-config and {frontend} required')
    selected = required[frontend]
    if frontend == 'verilator':
        version = subprocess.check_output([selected, '--version'], text=True).split()[1]
        if tuple(map(int, version.split('.')[:2])) < (5, 36):
            pytest.skip('Cocotb 2.1 requires Verilator 5.036 or newer')
    scratch = tmp_path / 'scratch'
    scratch.mkdir()
    log = scratch / 'argv.jsonl'
    executable = scratch / 'selected frontend'
    executable.write_text(
        f'#!{sys.executable}\n'
        'import json, os, sys\n'
        f'with open({str(log)!r}, "a", encoding="utf-8") as entries:\n'
        '    entries.write(json.dumps(sys.argv[1:]) + "\\n")\n'
        f'os.execv({selected!r}, [{selected!r}, *sys.argv[1:]])\n', encoding='utf-8',
    )
    executable.chmod(0o755)
    (tmp_path / 'smoke.py').write_text(
        'import cocotb\n'
        '@cocotb.test()\n'
        'async def smoke(dut):\n'
        '    assert dut._name.lower() == "processorci_top"\n', encoding='utf-8',
    )
    makefile = create_neutral_cocotb_makefile(
        _load(tmp_path, document, frontend), str(wrapper.parent), str(tmp_path / 'output'),
        str(tmp_path), False, frontend_path=executable, cocotb_name='smoke',
        makefile_path=scratch / 'Makefile',
    )
    assert Path(makefile) == scratch / 'Makefile'
    results = scratch / 'cocotb.xml'
    env = {**os.environ, 'PYTHONPATH': str(tmp_path), 'SIM': 'icarus'}
    completed = subprocess.run(
        ['make', '-f', makefile, 'regression', f'COCOTB_RESULTS_FILE={results}'],
        cwd=scratch, env=env, text=True, capture_output=True, timeout=60, check=False,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr
    assert results.is_file()
    return [json.loads(line) for line in log.read_text(encoding='utf-8').splitlines()]


def test_verilator_receives_ordered_stage_inputs_and_exact_tokens(tmp_path):
    document = _document('verilator')
    document['source_sets'] = {
        'files': ['excluded.sv', 'core.rtl'], 'include_dirs': ['sim includes'],
        'source_files': ['generator.scala'], 'language_overrides': {'core.rtl': 'systemverilog'},
        'stages': {'simulation': {
            'exclude': ['excluded.sv'], 'include': ['pkg.sv'],
            'ordered_override': {'files': ['pkg.sv', 'core.rtl'], 'reason': 'package dependency',
                                 'evidence_ref': 'test fixture', 'review_target': 'sample'},
        }},
    }
    flags = ['--language', '1800-2017', '-Wno-fatal']
    document['tool_options'] = {'simulation': {
        'defines': ['SIMULATION', 'FEATURE=7'], 'flags': {'verilator': flags, 'ghdl': ['--std=08']},
    }}
    (tmp_path / 'sim includes').mkdir()
    (tmp_path / 'pkg.sv').write_text('package sample_pkg; endpackage\n', encoding='utf-8')
    (tmp_path / 'core.rtl').write_text('module core; import sample_pkg::*; endmodule\n',
                                      encoding='utf-8')
    wrapper = _wrapper(tmp_path, 'verilator')
    argv = next(command for command in _run(tmp_path, document, 'verilator', wrapper)
                if command[0] == '-cc')
    assert argv[argv.index('--top-module') + 1] == 'processorci_top'
    assert [arg for arg in argv if arg.startswith('-D')] == ['-DSIMULATION', '-DFEATURE=7']
    assert argv[argv.index('--language'):argv.index('--language') + len(flags)] == flags
    assert argv.count('-Wno-fatal') == 1
    assert '+1800-2017ext+.rtl' in argv
    assert f'-I{tmp_path / "sim includes"}' in argv
    ordered = [tmp_path / 'pkg.sv', tmp_path / 'core.rtl', wrapper]
    assert [arg for arg in argv if arg in set(map(str, ordered))] == list(map(str, ordered))
    assert not any('excluded.sv' in arg or 'generator.scala' in arg for arg in argv)


@pytest.mark.parametrize('original', [
    pytest.param(['generator.scala'], id='spinalhdl-framework-original'),
    pytest.param(['missing-generator.scala'], id='unresolved-original'),
])
def test_original_hdl_label_does_not_select_neutral_frontend(tmp_path, original):
    """A generated framework original or an unresolved original never routes
    the neutral build; the selected compile inputs reach the chosen frontend."""
    document = _document('verilator')
    document['source_sets']['source_files'] = original
    (tmp_path / 'core.sv').write_text('module core; endmodule\n', encoding='utf-8')
    if original == ['generator.scala']:
        (tmp_path / 'generator.scala').write_text(
            'import spinal.core._\nclass Generator extends Component\n', encoding='utf-8')
    label = discover_source_hdl(
        tmp_path, top=None, sources=['core.sv'], overrides={},
        original_sources=original, generated=True,
    )
    assert label['simulation_hdls'] == ['SystemVerilog']
    if original == ['generator.scala']:
        assert label['main_hdl'] == 'SpinalHDL'
        assert label['hdl_status'] == 'detected'
    else:
        assert label['main_hdl'] is None
        assert label['hdl_status'] == 'unresolved'
        assert label['hdl_evidence']['original_source_errors'] == {
            'missing-generator.scala': 'source_missing'}
    wrapper = _wrapper(tmp_path, 'verilator')
    argv = next(command for command in _run(tmp_path, document, 'verilator', wrapper)
                if command[0] == '-cc')
    assert argv[argv.index('--top-module') + 1] == 'processorci_top'
    assert str(tmp_path / 'core.sv') in argv
    assert not any('generator' in arg for arg in argv)


def test_ghdl_receives_work_sources_in_contract_order(tmp_path):
    document = _document('ghdl')
    document['source_sets']['files'] = ['pkg.vhd', {'file': 'core.vhd', 'library': 'work'}]
    flags = ['--std=08', '-fexplicit']
    document['tool_options'] = {'simulation': {'flags': {'ghdl': flags}}}
    (tmp_path / 'pkg.vhd').write_text('package p is end package;\n', encoding='utf-8')
    (tmp_path / 'core.vhd').write_text('entity core is end; architecture rtl of core is begin end;\n',
                                      encoding='utf-8')
    wrapper = _wrapper(tmp_path, 'ghdl')
    invocations = _run(tmp_path, document, 'ghdl', wrapper)
    analysed = [command for command in invocations if command[0] == '-a']
    assert [command[1:3] for command in analysed] == [flags, flags]
    assert [command[-1] for command in analysed] == [str(tmp_path / 'pkg.vhd'),
                                                     str(tmp_path / 'core.vhd')]
    assert all('--work=work' in command for command in analysed)
    assert next(command for command in invocations if command[0] == '-i')[-1] == str(wrapper)


def _library_wrapper(tmp_path):
    wrappers = tmp_path / 'wrappers'
    wrappers.mkdir(exist_ok=True)
    wrapper = wrappers / 'sample_wrapper.vhdl'
    wrapper.write_text(
        'library ieee;\n'
        'use ieee.std_logic_1164.all;\n'
        'library support;\n'
        'use support.support_pkg.all;\n'
        'library aux;\n'
        'use work.work_pkg.all;\n'
        'entity processorci_top is port (sys_clk : in std_logic); end;\n'
        'architecture rtl of processorci_top is\n'
        '  component aux_core is port (clk : in std_logic); end component;\n'
        '  for inst : aux_core use entity aux.aux_core(rtl);\n'
        '  signal bound : integer range 0 to WIDTH - 1;\n'
        '  signal tag : integer range 0 to TOP_TAG;\n'
        'begin\n'
        '  inst : aux_core port map (clk => sys_clk);\n'
        'end architecture;\n', encoding='utf-8',
    )
    return wrapper


def test_ghdl_preserves_named_library_sources_and_wrapper_position(tmp_path):
    document = _document('ghdl')
    document['source_sets']['files'] = [
        {'file': 'support_pkg.vhd', 'library': 'support'},
        {'file': 'aux_pkg.vhd', 'library': 'aux'},
        {'file': 'support_extension.vhd', 'library': 'support'},
        {'file': 'aux_core.vhd', 'library': 'aux'},
        'work_pkg.vhd',
    ]
    document['elaboration']['top'] = 'aux_core'
    document['tool_options'] = {'simulation': {'flags': {'ghdl': ['--std=08', '-fexplicit']}}}
    (tmp_path / 'support_pkg.vhd').write_text(
        'package support_pkg is constant WIDTH : integer := 8; end package;\n', encoding='utf-8')
    (tmp_path / 'aux_pkg.vhd').write_text(
        'library support; use support.support_pkg.all;\n'
        'package aux_pkg is constant STAGE : integer := WIDTH - 1; end package;\n',
        encoding='utf-8')
    (tmp_path / 'support_extension.vhd').write_text(
        'library aux; use aux.aux_pkg.all;\n'
        'package support_extension is constant TOP_TAG : integer := STAGE; end package;\n',
        encoding='utf-8')
    (tmp_path / 'aux_core.vhd').write_text(
        'library ieee;\n'
        'use ieee.std_logic_1164.all;\n'
        'library aux;\n'
        'use aux.aux_pkg.all;\n'
        'entity aux_core is port (clk : in std_logic); end entity;\n'
        'architecture rtl of aux_core is\n'
        '  signal phase : integer range 0 to STAGE;\n'
        'begin\n'
        'end architecture;\n', encoding='utf-8')
    (tmp_path / 'work_pkg.vhd').write_text(
        'library support; use support.support_extension.all;\n'
        'package work_pkg is constant TOP_TAG : integer := support.support_extension.TOP_TAG; end package;\n',
        encoding='utf-8')
    wrapper = _library_wrapper(tmp_path)
    invocations = _run(tmp_path, document, 'ghdl', wrapper)
    analysed = [command for command in invocations if command[0] == '-a']

    def library_of(command):
        flag = next(argument for argument in command if argument.startswith('--work='))
        return flag.split('=', 1)[1]

    assert [library_of(command) for command in analysed] == ['support', 'aux', 'support', 'aux', 'work']
    assert [command[-1] for command in analysed] == [str(tmp_path / name) for name in (
        'support_pkg.vhd', 'aux_pkg.vhd', 'support_extension.vhd', 'aux_core.vhd', 'work_pkg.vhd')]
    assert all(command[1:3] == ['--std=08', '-fexplicit'] for command in analysed)
    wrapper_analysis = next(command for command in invocations if command[0] == '-i')
    assert wrapper_analysis[-1] == str(wrapper)
    assert invocations.index(wrapper_analysis) > invocations.index(analysed[-1])
    elaborated = next(command for command in invocations if command[0] == '-m')
    assert elaborated[-2:] == ['--work=work', 'processorci_top']
    assert any(command[0] == '-r' for command in invocations)


@pytest.mark.parametrize('flag', ['--top-module', '-GWIDTH=8', '-f', '+define+FEATURE=1'])
def test_unsupported_options_fail_before_writing_makefile(tmp_path, flag):
    document = _document('verilator')
    document['tool_options'] = {'simulation': {'flags': {'verilator': [flag]}}}
    (tmp_path / 'core.sv').touch()
    wrapper = _wrapper(tmp_path, 'verilator')
    with pytest.raises(ValueError, match='unsupported neutral verilator simulation flag'):
        create_neutral_cocotb_makefile(
            _load(tmp_path, document, 'verilator'), str(wrapper.parent), str(tmp_path / 'output'),
            str(tmp_path), False, frontend_path=sys.executable,
        )
    assert not (tmp_path / 'output').exists()


def test_named_vhdl_libraries_and_mismatched_wrapper_fail_closed(tmp_path):
    document = _document('ghdl')
    document['source_sets']['files'] = [{'file': 'core.vhd', 'library': 'support lib'}]
    (tmp_path / 'core.vhd').touch()
    wrapper = _wrapper(tmp_path, 'ghdl')
    with pytest.raises(ValueError, match='unsupported neutral ghdl VHDL library name'):
        create_neutral_cocotb_makefile(
            _load(tmp_path, document, 'ghdl'), str(wrapper.parent), str(tmp_path / 'output'),
            str(tmp_path), False, frontend_path=sys.executable,
        )
    assert not (tmp_path / 'output').exists()
    document['source_sets']['files'] = [{'file': 'core.vhd', 'library': 'support'}]
    document['elaboration']['top'] = 'different_core'
    with pytest.raises(ValueError, match='must instantiate resolved core top'):
        create_neutral_cocotb_makefile(
            _load(tmp_path, document, 'ghdl'), str(wrapper.parent), str(tmp_path / 'output'),
            str(tmp_path), False, frontend_path=sys.executable,
        )
