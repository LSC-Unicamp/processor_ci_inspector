"""A bounded neutral VHDL fixture observed through GHDL and Cocotb.

One small ``core-config/v1`` 1.1.0 document selects four VHDL sources in
interleaved libraries (``support``, ``aux``, ``support``, ``work``) plus the
native ``processorci_top`` wrapper. The run is simulation evidence only: the
Cocotb test drives the wrapper clock, holds and releases reset, and answers two
instruction fetch requests with observable asserted values. No static CSV
comparison applies to this synthetic fixture and no waveform is captured.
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

SUPPORT_PKG = """\
package support_pkg is
  constant ADDR_WIDTH : natural := 4;
  constant DATA_WIDTH : natural := 8;
end package support_pkg;
"""

AUX_PKG = """\
library ieee;
use ieee.std_logic_1164.all;
library support;
use support.support_pkg.all;

package aux_pkg is
  constant RESET_LEVEL : std_logic := '1';
  constant RESET_PC : std_logic_vector(ADDR_WIDTH - 1 downto 0) := (others => '0');
end package aux_pkg;
"""

SUPPORT_FETCH_PKG = """\
library ieee;
use ieee.std_logic_1164.all;
library support;
use support.support_pkg.all;
library aux;
use aux.aux_pkg.all;

package support_fetch_pkg is
  constant FETCH_RESPONSE : std_logic_vector(DATA_WIDTH - 1 downto 0) := "10100011";
  constant FIRST_REQUEST_PC : std_logic_vector(ADDR_WIDTH - 1 downto 0) := RESET_PC;
end package support_fetch_pkg;
"""

SAMPLE_CORE = """\
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
library support;
use support.support_pkg.all;
use support.support_fetch_pkg.all;
library aux;
use aux.aux_pkg.all;

entity sample_core is
  port (
    clk       : in  std_logic;
    rst       : in  std_logic;
    mem_req   : out std_logic;
    mem_addr  : out std_logic_vector(ADDR_WIDTH - 1 downto 0);
    mem_rdy   : in  std_logic;
    mem_rdata : in  std_logic_vector(DATA_WIDTH - 1 downto 0);
    obs_pc    : out std_logic_vector(ADDR_WIDTH - 1 downto 0);
    obs_instr : out std_logic_vector(DATA_WIDTH - 1 downto 0);
    obs_done  : out std_logic
  );
end entity sample_core;

architecture rtl of sample_core is
  signal pc    : unsigned(ADDR_WIDTH - 1 downto 0) := (others => '0');
  signal instr : std_logic_vector(DATA_WIDTH - 1 downto 0) := (others => '0');
  signal busy  : std_logic := '0';
  signal done  : std_logic := '0';
begin
  assert FETCH_RESPONSE'length = DATA_WIDTH
    report "fetch program image disagrees with the data path width"
    severity failure;

  process (clk)
  begin
    if rising_edge(clk) then
      if rst = RESET_LEVEL then
        pc <= unsigned(FIRST_REQUEST_PC);
        instr <= (others => '0');
        busy <= '0';
        done <= '0';
      else
        if busy = '0' then
          busy <= '1';
        end if;
        if busy = '1' and mem_rdy = '1' then
          instr <= mem_rdata;
          done <= '1';
          pc <= pc + 1;
          busy <= '0';
        end if;
      end if;
    end if;
  end process;

  mem_req <= busy;
  mem_addr <= std_logic_vector(pc);
  obs_pc <= std_logic_vector(pc);
  obs_instr <= instr;
  obs_done <= done;
end architecture rtl;
"""

WRAPPER = """\
library ieee;
use ieee.std_logic_1164.all;
library support;
use support.support_pkg.all;

entity processorci_top is
  port (
    sys_clk         : in  std_logic;
    sys_rst         : in  std_logic;
    mem_req         : out std_logic;
    mem_addr        : out std_logic_vector(ADDR_WIDTH - 1 downto 0);
    mem_rdy         : in  std_logic;
    mem_rdata       : in  std_logic_vector(DATA_WIDTH - 1 downto 0);
    core_pc         : out std_logic_vector(ADDR_WIDTH - 1 downto 0);
    core_instr      : out std_logic_vector(DATA_WIDTH - 1 downto 0);
    core_fetch_done : out std_logic
  );
end entity processorci_top;

architecture rtl of processorci_top is
  component sample_core is
    port (
      clk       : in  std_logic;
      rst       : in  std_logic;
      mem_req   : out std_logic;
      mem_addr  : out std_logic_vector(ADDR_WIDTH - 1 downto 0);
      mem_rdy   : in  std_logic;
      mem_rdata : in  std_logic_vector(DATA_WIDTH - 1 downto 0);
      obs_pc    : out std_logic_vector(ADDR_WIDTH - 1 downto 0);
      obs_instr : out std_logic_vector(DATA_WIDTH - 1 downto 0);
      obs_done  : out std_logic
    );
  end component;
begin
  u_core : component sample_core
    port map (
      clk => sys_clk,
      rst => sys_rst,
      mem_req => mem_req,
      mem_addr => mem_addr,
      mem_rdy => mem_rdy,
      mem_rdata => mem_rdata,
      obs_pc => core_pc,
      obs_instr => core_instr,
      obs_done => core_fetch_done
    );
end architecture rtl;
"""

OBSERVATION = """\
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, ReadOnly, RisingEdge

FETCH_RESPONSE = 0b10100011
SECOND_RESPONSE = 0b01011100


@cocotb.test()
async def observe_clock_reset_and_fetch(dut):
    clock = Clock(dut.sys_clk, 10, unit='ns')
    cocotb.start_soon(clock.start())
    dut.sys_rst.value = 1
    dut.mem_rdy.value = 0
    dut.mem_rdata.value = 0

    # Reset holds the fetch engine idle at its reset program counter.
    for _ in range(3):
        await RisingEdge(dut.sys_clk)
        await ReadOnly()
        assert dut.mem_req.value == 0, 'reset must keep the request low'
        assert dut.core_pc.value == 0, 'reset must hold the reset PC'
        assert dut.core_fetch_done.value == 0

    # Release reset between edges; the first free edge arms a fetch request.
    await FallingEdge(dut.sys_clk)
    dut.sys_rst.value = 0
    await RisingEdge(dut.sys_clk)
    await ReadOnly()
    assert dut.mem_req.value == 1
    assert dut.mem_addr.value == 0

    # Respond to the first instruction fetch and capture the word.
    await FallingEdge(dut.sys_clk)
    dut.mem_rdata.value = FETCH_RESPONSE
    dut.mem_rdy.value = 1
    await RisingEdge(dut.sys_clk)
    await ReadOnly()
    assert dut.core_instr.value == FETCH_RESPONSE
    assert dut.core_pc.value == 1
    assert dut.core_fetch_done.value == 1
    await FallingEdge(dut.sys_clk)
    dut.mem_rdy.value = 0

    # The engine requests the next word at the incremented PC.
    await RisingEdge(dut.sys_clk)
    await ReadOnly()
    assert dut.mem_req.value == 1
    assert dut.mem_addr.value == 1
    await FallingEdge(dut.sys_clk)
    dut.mem_rdata.value = SECOND_RESPONSE
    dut.mem_rdy.value = 1
    await RisingEdge(dut.sys_clk)
    await ReadOnly()
    assert dut.core_instr.value == SECOND_RESPONSE
    assert dut.core_pc.value == 2
"""

# Ordered simulation selection: two libraries interleave around the third.
DOCUMENT = {
    'kind': 'core-config', 'schema_version': '1.1.0',
    'config_key': 'hdl3a', 'name': 'HDL3A', 'folder': 'hdl3a',
    'repository': 'https://example.invalid/hdl3a', 'source_revision': 'abc123',
    'source_sets': {'files': [
        {'file': 'support_pkg.vhd', 'library': 'support'},
        {'file': 'aux_pkg.vhd', 'library': 'aux'},
        {'file': 'support_fetch_pkg.vhd', 'library': 'support'},
        'sample_core.vhd',
    ]},
    'elaboration': {'top': 'sample_core'},
    'tool_options': {'simulation': {'flags': {'ghdl': ['--std=08', '-fexplicit']}}},
}

SOURCE_NAMES = ['support_pkg.vhd', 'aux_pkg.vhd', 'support_fetch_pkg.vhd', 'sample_core.vhd']
SOURCE_LIBRARIES = ['support', 'aux', 'support', 'work']


def _write_fixture(tmp_path):
    configuration = tmp_path / 'hdl3a.json'
    configuration.write_text(json.dumps(DOCUMENT), encoding='utf-8')
    for name, text in zip(SOURCE_NAMES, [SUPPORT_PKG, AUX_PKG, SUPPORT_FETCH_PKG, SAMPLE_CORE]):
        (tmp_path / name).write_text(text, encoding='utf-8')
    (tmp_path / 'hdl3a_observation.py').write_text(OBSERVATION, encoding='utf-8')
    wrappers = tmp_path / 'wrappers'
    wrappers.mkdir(exist_ok=True)
    wrapper = wrappers / 'hdl3a_wrapper.vhdl'
    wrapper.write_text(WRAPPER, encoding='utf-8')
    return configuration, wrapper


def _load(tmp_path):
    return load_inspector_inputs(
        tmp_path / 'hdl3a.json', source_root=tmp_path, source_revision='abc123',
        frontend='ghdl', frontend_version='test-version', defaults={'timeout_seconds': 30},
    )


def _run(tmp_path, wrapper):
    required = {name: shutil.which(name) for name in ('make', 'cocotb-config', 'ghdl')}
    if not all(required.values()):
        pytest.skip('make, cocotb-config and ghdl required')
    scratch = tmp_path / 'scratch'
    scratch.mkdir()
    log = scratch / 'argv.jsonl'
    selected = required['ghdl']
    executable = scratch / 'selected frontend'
    executable.write_text(
        f'#!{sys.executable}\n'
        'import json, os, sys\n'
        f'with open({str(log)!r}, "a", encoding="utf-8") as entries:\n'
        '    entries.write(json.dumps(sys.argv[1:]) + "\\n")\n'
        f'os.execv({selected!r}, [{selected!r}, *sys.argv[1:]])\n',
        encoding='utf-8',
    )
    executable.chmod(0o755)
    makefile = create_neutral_cocotb_makefile(
        _load(tmp_path), str(wrapper.parent), str(tmp_path / 'output'),
        str(tmp_path), False, frontend_path=executable,
        cocotb_name='hdl3a_observation', makefile_path=scratch / 'Makefile',
    )
    results = scratch / 'cocotb.xml'
    env = {
        **os.environ,
        'PATH': f"{Path(sys.executable).parent}:{os.environ.get('PATH', '')}",
        'PYTHONPATH': str(tmp_path),
    }
    completed = subprocess.run(
        ['make', '-f', makefile, 'regression', f'COCOTB_RESULTS_FILE={results}'],
        cwd=scratch, env=env, text=True, capture_output=True, timeout=120, check=False,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr
    assert results.is_file()
    return [json.loads(line) for line in log.read_text(encoding='utf-8').splitlines()], results


def _library_of(command):
    flag = next(argument for argument in command if argument.startswith('--work='))
    return flag.split('=', 1)[1]


def test_ghdl_fixture_observes_clock_reset_and_fetch_requests(tmp_path):
    _, wrapper = _write_fixture(tmp_path)
    invocations, results = _run(tmp_path, wrapper)

    # The captured frontend argv keeps the selected order and library flags.
    analysed = [command for command in invocations if command[0] == '-a']
    assert [command[-1] for command in analysed] == [str(tmp_path / name) for name in SOURCE_NAMES]
    assert [_library_of(command) for command in analysed] == SOURCE_LIBRARIES
    assert all(command[1:3] == ['--std=08', '-fexplicit'] for command in analysed)
    assert all(str(wrapper) not in command for command in analysed)

    wrapper_analysis = next(command for command in invocations if command[0] == '-i')
    assert wrapper_analysis[-1] == str(wrapper)
    assert invocations.index(wrapper_analysis) > invocations.index(analysed[-1])
    elaborated = next(command for command in invocations if command[0] == '-m')
    assert elaborated[-2:] == ['--work=work', 'processorci_top']
    ran = [command for command in invocations if command[0] == '-r']
    assert len(ran) == 1
    assert ran[0][-2] == 'processorci_top'
    assert ran[0][-1].startswith('--vpi=')

    # The Cocotb observation itself passed against the wrapper ports.
    suite = ElementTree.parse(results).getroot().find('testsuite')
    assert suite is not None
    # Cocotb 2.1 may omit suite counters; the case and failure nodes carry
    # the actual pass/fail evidence.
    cases = suite.findall('testcase')
    assert len(cases) == 1
    assert cases[0].get('name') == 'observe_clock_reset_and_fetch'
    assert not cases[0].findall('failure') + cases[0].findall('error') + cases[0].findall('skipped')


def test_missing_native_wrapper_fails_before_any_makefile(tmp_path):
    _write_fixture(tmp_path)
    # Replace the fixture wrapper with an empty wrapper directory.
    (tmp_path / 'wrappers' / 'hdl3a_wrapper.vhdl').unlink()
    with pytest.raises(FileNotFoundError, match='requires a processorci_top wrapper'):
        create_neutral_cocotb_makefile(
            _load(tmp_path), str(tmp_path / 'wrappers'), str(tmp_path / 'output'),
            str(tmp_path), False, frontend_path=sys.executable,
        )
    assert not (tmp_path / 'output').exists()
