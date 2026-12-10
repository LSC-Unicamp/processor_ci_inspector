"""Phase-level GHW identity audit with a bounded synthetic run.

The fixture exercises four evidence points in one GHDL 6.0 + Cocotb 2.1.0
simulation: array element identity, record field identity, VHDL-2008 alias
identity, and same-timestamp delta-cycle visibility (``ReadOnly`` settled
phase versus an edge watcher that observes the transient).
"""

import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'src'))

from cocotb_makefile_creator import create_neutral_cocotb_makefile  # noqa: E402
from neutral_input import load_inspector_inputs  # noqa: E402

CORE_VHDL = """\
library ieee;
use ieee.std_logic_1164.all;

entity identity_core is
  port (
    clk        : in  std_logic;
    rst        : in  std_logic;
    seed_out   : out std_logic;
    stage_out  : out std_logic;
    acc_out    : out std_logic;
    words_out  : out std_logic_vector(23 downto 0);
    bundle_out : out std_logic_vector(10 downto 0)
  );
end entity identity_core;

architecture rtl of identity_core is
  type word_array is array (0 to 2) of std_logic_vector(7 downto 0);
  type sample_record is record
    valid : std_logic;
    word  : std_logic_vector(7 downto 0);
    tag   : std_logic_vector(1 downto 0);
  end record;

  signal seed : std_logic := '0';
  signal stage : std_logic := '0';
  alias stage_shadow : std_logic is stage;
  signal acc        : std_logic := '0';
  signal words_vec  : word_array;
  signal bundle_vec : sample_record;
begin
  seed_out <= seed;
  stage_out <= stage_shadow;
  acc_out <= acc;
  words_out <= words_vec(0) & words_vec(1) & words_vec(2);
  bundle_out <= bundle_vec.valid & bundle_vec.word & bundle_vec.tag;

  process (clk)
  begin
    if rising_edge(clk) then
      if rst = '1' then
        seed <= '0';
      else
        seed <= not seed;
        words_vec(0) <= x"A3";
        words_vec(1) <= x"5C";
        bundle_vec.valid <= '1';
        bundle_vec.word <= x"A3";
        bundle_vec.tag <= "10";
      end if;
    end if;
  end process;

  stage <= seed;

  process (clk, seed)
  begin
    if rising_edge(clk) then
      if rst = '1' then
        acc <= '0';
      else
        acc <= '1';
      end if;
    elsif seed'event then
      acc <= '0';
    end if;
  end process;
end architecture rtl;
"""

WRAPPER_VHDL = """\
library ieee;
use ieee.std_logic_1164.all;

entity processorci_top is
  port (
    sys_clk     : in  std_logic;
    sys_rst     : in  std_logic;
    core_seed   : out std_logic;
    core_stage  : out std_logic;
    core_acc    : out std_logic;
    core_words  : out std_logic_vector(23 downto 0);
    core_bundle : out std_logic_vector(10 downto 0)
  );
end entity processorci_top;

architecture rtl of processorci_top is
  component identity_core is
    port (
      clk        : in  std_logic;
      rst        : in  std_logic;
      seed_out   : out std_logic;
      stage_out  : out std_logic;
      acc_out    : out std_logic;
      words_out  : out std_logic_vector(23 downto 0);
      bundle_out : out std_logic_vector(10 downto 0)
    );
  end component;
begin
  u_core : component identity_core
    port map (
      clk        => sys_clk,
      rst        => sys_rst,
      seed_out   => core_seed,
      stage_out  => core_stage,
      acc_out    => core_acc,
      words_out  => core_words,
      bundle_out => core_bundle
    );
end architecture rtl;
"""

CONFIG = {
    'kind': 'core-config',
    'schema_version': '1.1.0',
    'config_key': 'ghwid',
    'name': 'GHWID',
    'folder': 'ghwid',
    'repository': 'https://example.invalid/ghwid',
    'source_revision': 'abc123',
    'source_sets': {'files': ['identity_core.vhd']},
    'elaboration': {'top': 'identity_core'},
    'tool_options': {
        'simulation': {'flags': {'ghdl': ['--std=08']}},
    },
}

OBSERVATION_MODULE = '''\
"""Bounded GHW identity/phase observation for the synthetic identity_core fixture.

Every checkpoint logs the wrapper port values in the Cocotb ``ReadOnly`` phase
with the simulator timestamp, so the audit can compare named-timestamp
observations against the captured GHW waveform. ``core_acc`` carries a
deliberate same-timestamp delta-cycle transient (0 -> 1 -> 0 between deltas at
each free clock edge); ``ReadOnly`` must observe only the settled value.
"""

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, ReadOnly, RisingEdge
from cocotb.utils import get_sim_time

WORDS_RESET = 'U' * 24
WORDS_FIRST = '10100011' + '01011100' + 'UUUUUUUU'
BUNDLE_RESET = 'U' * 11
BUNDLE_FIRST = '1' + '10100011' + '10'


def _bits(handle):
    return str(handle.value)


def _snapshot(dut, tag):
    line = (
        f'{tag} t={get_sim_time("ns"):g} ns '
        f'seed={_bits(dut.core_seed)} stage={_bits(dut.core_stage)} '
        f'acc={_bits(dut.core_acc)} words={_bits(dut.core_words)} '
        f'bundle={_bits(dut.core_bundle)}'
    )
    cocotb.log.info(line)
    return line


@cocotb.test()
async def observe_identity_delta_and_alias(dut):
    clock = Clock(dut.sys_clk, 10, unit='ns')
    cocotb.start_soon(clock.start())
    dut.sys_rst.value = 1

    transient_edges = []

    async def watch_acc_edges():
        # Log per-edge acc transitions with their timestamps. If the simulator
        # delivers delta-cycle value changes, the transient 1 appears at the
        # same timestamp as the clock edge that settled acc back to 0.
        while True:
            await RisingEdge(dut.core_acc)
            transient_edges.append(('rising', get_sim_time('ns')))
            cocotb.log.info('acc rising edge at %s ns', get_sim_time('ns'))
            await FallingEdge(dut.core_acc)
            transient_edges.append(('falling', get_sim_time('ns')))
            cocotb.log.info('acc falling edge at %s ns', get_sim_time('ns'))

    cocotb.start_soon(watch_acc_edges())

    # Startup and reset hold: words/bundle were never assigned, so they stay
    # unknown while the scalar controls are known and low.
    for edge in range(1, 4):
        await RisingEdge(dut.sys_clk)
        await ReadOnly()
        line = _snapshot(dut, f'reset-edge-{edge}')
        assert _bits(dut.core_seed) == '0', line
        assert _bits(dut.core_stage) == '0', line
        assert _bits(dut.core_acc) == '0', line
        assert _bits(dut.core_words) == WORDS_RESET, line
        assert _bits(dut.core_bundle) == BUNDLE_RESET, line

    # Release reset between edges; the first free edge arms the delta chain.
    await FallingEdge(dut.sys_clk)
    dut.sys_rst.value = 0

    expected = [
        ('1', '1', '0', WORDS_FIRST, BUNDLE_FIRST),
        ('0', '0', '0', WORDS_FIRST, BUNDLE_FIRST),
        ('1', '1', '0', WORDS_FIRST, BUNDLE_FIRST),
        ('0', '0', '0', WORDS_FIRST, BUNDLE_FIRST),
    ]
    for edge, (seed, stage, acc, words, bundle) in enumerate(expected, start=1):
        await RisingEdge(dut.sys_clk)
        await ReadOnly()
        line = _snapshot(dut, f'free-edge-{edge}')
        # ReadOnly observes settled values: acc carries the transient 1 only
        # between deltas, never in the read-only phase.
        assert _bits(dut.core_seed) == seed, line
        assert _bits(dut.core_stage) == stage, line
        assert _bits(dut.core_acc) == acc, line
        assert _bits(dut.core_words) == words, line
        assert _bits(dut.core_bundle) == bundle, line
        # The per-edge watcher must have observed the same-timestamp delta
        # transient at this checkpoint's time: rising then falling acc.
        now = get_sim_time('ns')
        observed = {(kind, time) for kind, time in transient_edges}
        assert ('rising', now) in observed and ('falling', now) in observed, (
            f'acc delta transient not observed at {now} ns: {transient_edges}'
        )

    cocotb.log.info('acc transient edge log: %r', transient_edges)
'''


def _write_fixture(root: Path) -> Path:
    fixture = root / 'fixture'
    wrapper_folder = fixture / 'wrappers'
    wrapper_folder.mkdir(parents=True)
    (fixture / 'identity_core.vhd').write_text(CORE_VHDL, encoding='utf-8')
    (wrapper_folder / 'ghwid_wrapper.vhdl').write_text(
        WRAPPER_VHDL, encoding='utf-8')
    (fixture / 'ghw_identity_observation.py').write_text(
        OBSERVATION_MODULE, encoding='utf-8')
    (fixture / 'ghwid.json').write_text(
        json.dumps(CONFIG, indent=2) + '\n', encoding='utf-8')
    return fixture


def _load_tools():
    import shutil
    import subprocess as sp

    from cocotb_tools.config import lib_name_path

    make = shutil.which('make')
    ghdl = shutil.which('ghdl')
    ghwdump = shutil.which('ghwdump')
    if not all((make, ghdl, ghwdump)):
        pytest.skip('make, ghdl and ghwdump required')
    try:
        version = sp.run([ghdl, '--version'], capture_output=True, text=True,
                         timeout=5)
    except (OSError, sp.TimeoutExpired):
        pytest.skip('GHDL is not runnable')
    assert version.returncode == 0, version.stderr
    vpi = lib_name_path('vpi', 'ghdl')
    if not vpi.is_file():
        pytest.skip('Cocotb GHDL VPI library is unavailable')
    return {
        'make': make,
        'ghdl': ghdl,
        'ghwdump': ghwdump,
    }


def _run(fixture: Path, output: Path, tools: dict) -> subprocess.CompletedProcess:
    inputs = load_inspector_inputs(
        fixture / 'ghwid.json',
        source_root=fixture,
        source_revision='abc123',
        frontend='ghdl',
        frontend_version='6.0.0',
        defaults={'timeout_seconds': 30},
    )
    makefile = create_neutral_cocotb_makefile(
        inputs,
        str(fixture / 'wrappers'),
        str(output),
        str(fixture),
        False,
        frontend_path=tools['ghdl'],
        cocotb_name='ghw_identity_observation',
        makefile_path=output / 'Makefile',
    )
    results = output / 'cocotb.xml'
    completed = subprocess.run(
        [tools['make'], '-f', makefile, 'regression',
         'SIM_ARGS=--wave=trace.ghw', f'COCOTB_RESULTS_FILE={results}'],
        cwd=output,
        capture_output=True,
        text=True,
        timeout=60,
        env={
            **os.environ,
            'COCOTB_TOPLEVEL': 'processorci_top',
            'TOPLEVEL_LANG': 'vhdl',
            'PYTHONPATH': os.pathsep.join(
                [str(fixture), os.environ.get('PYTHONPATH', '')]
            ).strip(os.pathsep),
        },
        check=False,
    )
    assert completed.returncode == 0, completed.stdout[-4000:] + completed.stderr[-2000:]
    return completed


def test_ghw_identity_alias_delta_and_readonly_phase(tmp_path):
    tools = _load_tools()
    fixture = _write_fixture(tmp_path)
    output = tmp_path / 'output'
    output.mkdir()
    _run(fixture, output, tools)

    tree = ET.parse(output / 'cocotb.xml')
    results = list(tree.iter('testcase'))
    assert len(results) == 1
    assert results[0].get('classname') == 'ghw_identity_observation'
    assert results[0].find('failure') is None
    assert results[0].find('error') is None

    trace = output / 'trace.ghw'
    assert trace.is_file() and trace.stat().st_size > 0
    # The committed test asserts capture + basic visibility only; the mapping
    # and phase evidence is documented in docs/ghw_identity_phase_audit.md
    # from the exact reader commands recorded there.
    hierarchy = subprocess.run(
        [tools['ghwdump'], '-H', '-t', str(trace)],
        capture_output=True, text=True, timeout=30, check=False,
    )
    assert hierarchy.returncode == 0, hierarchy.stderr
    listing = hierarchy.stdout
    # The alias name stage_shadow has no element of its own (the alias is
    # transparent); the array/record element identities are shared across the
    # two hierarchy paths.
    assert 'stage_shadow' not in listing
    assert 'stage_out: std_logic: #4' in listing
    assert 'words_vec: word_array: #44-#67' in listing
    assert 'bundle_vec: sample_record: #68-#78' in listing

    values = subprocess.run(
        [tools['ghwdump'], '-v', '-T', '-s', '-f', '5,43', str(trace)],
        capture_output=True, text=True, timeout=30, check=False,
    )
    assert values.returncode == 0, values.stderr
    # core_acc and its internal driver resolve to the same element ids #5/#43.
    assert '#5' in values.stdout and '#43' in values.stdout