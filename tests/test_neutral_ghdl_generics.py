"""Selected VHDL generics reach the native GHDL run through the wrapper."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from cocotb_makefile_creator import create_neutral_cocotb_makefile
from neutral_input import load_inspector_inputs


CORE = """\
library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all;
entity core is generic (WIDTH : natural := 4);
  port (obs_width : out std_logic_vector(7 downto 0)); end;
architecture rtl of core is begin
  obs_width <= std_logic_vector(to_unsigned(WIDTH, 8));
end architecture;
"""


def _inputs(tmp_path):
    document = {
        'kind': 'core-config', 'schema_version': '1.1.0',
        'config_key': 'sample', 'name': 'Sample', 'folder': 'sample',
        'repository': 'https://example.invalid/sample', 'source_revision': 'abc123',
        'source_sets': {'files': ['core.vhd']}, 'elaboration': {'top': 'core'},
        'design': {'family': 'sample', 'selected_values': {'WIDTH': 9}},
    }
    (tmp_path / 'sample.json').write_text(json.dumps(document), encoding='utf-8')
    (tmp_path / 'core.vhd').write_text(CORE, encoding='utf-8')
    catalog = {'parameters': [{'name': 'WIDTH', 'type': 'int',
                               'application': {'kind': 'vhdl_generic', 'target': 'WIDTH'}}]}
    return load_inspector_inputs(
        tmp_path / 'sample.json', source_root=tmp_path, source_revision='abc123',
        frontend='ghdl', frontend_version='6.0.0', defaults={'timeout_seconds': 10},
        catalog=catalog,
    )


def _wrapper(tmp_path, forwarded=True):
    folder = tmp_path / 'wrappers'
    folder.mkdir(exist_ok=True)
    wrapper = folder / 'sample_wrapper.vhdl'
    mapping = 'generic map (WIDTH => WIDTH)' if forwarded else ''
    wrapper.write_text(
        'library ieee; use ieee.std_logic_1164.all;\n'
        'entity processorci_top is generic (WIDTH : natural := 4);\n'
        '  port (obs_width : out std_logic_vector(7 downto 0)); end;\n'
        'architecture rtl of processorci_top is begin\n'
        f'  cpu : entity work.core {mapping} port map (obs_width => obs_width);\n'
        'end architecture;\n', encoding='utf-8',
    )
    return wrapper


def test_unforwarded_selected_generic_fails_before_makefile(tmp_path):
    inputs = _inputs(tmp_path)
    wrapper = _wrapper(tmp_path, forwarded=False)
    with pytest.raises(ValueError, match='does not directly forward selected VHDL generic'):
        create_neutral_cocotb_makefile(
            inputs, str(wrapper.parent), str(tmp_path / 'output'), str(tmp_path), False,
            frontend_path=sys.executable,
        )
    assert not (tmp_path / 'output').exists()


def test_selected_generic_changes_native_wrapper_value(tmp_path):
    if not Path('/usr/bin/ghdl').is_file() or not all(
        shutil.which(command) for command in ('make', 'cocotb-config')
    ):
        pytest.skip('GHDL, Make and Cocotb required')
    inputs = _inputs(tmp_path)
    wrapper = _wrapper(tmp_path)
    log = tmp_path / 'argv.jsonl'
    frontend = tmp_path / 'selected-ghdl'
    frontend.write_text(
        f'#!{sys.executable}\n'
        'import json, os, sys\n'
        f'with open({str(log)!r}, "a", encoding="utf-8") as out:\n'
        '    out.write(json.dumps(sys.argv[1:]) + "\\n")\n'
        'os.execv("/usr/bin/ghdl", ["/usr/bin/ghdl", *sys.argv[1:]])\n',
        encoding='utf-8',
    )
    frontend.chmod(0o755)
    (tmp_path / 'probe.py').write_text(
        'import cocotb\n'
        'from cocotb.triggers import Timer\n'
        '@cocotb.test()\n'
        'async def selected(dut):\n'
        '    await Timer(1, unit="ns")\n'
        '    assert int(dut.obs_width.value) == 9\n', encoding='utf-8',
    )
    makefile = create_neutral_cocotb_makefile(
        inputs, str(wrapper.parent), str(tmp_path / 'output'), str(tmp_path), False,
        frontend_path=frontend, cocotb_name='probe', makefile_path=tmp_path / 'Makefile',
    )
    result = subprocess.run(
        ['make', '-f', makefile, 'regression', 'SIM_ARGS=--wave=trace.ghw',
         f'COCOTB_RESULTS_FILE={tmp_path / "result.xml"}'],
        cwd=tmp_path, env={**os.environ, 'PYTHONPATH': str(tmp_path)},
        text=True, capture_output=True, timeout=60, check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert (tmp_path / 'trace.ghw').is_file()
    argv = [json.loads(line) for line in log.read_text(encoding='utf-8').splitlines()]
    run = next(command for command in argv if command[0] == '-r')
    assert run.index('processorci_top') < run.index('-gWIDTH=9')
    assert any(argument.startswith('--vpi=') for argument in run)
    assert '--wave=trace.ghw' in run
    assert run.count('-gWIDTH=9') == 1
    assert all('-gWIDTH=9' not in command for command in argv if command[0] != '-r')
