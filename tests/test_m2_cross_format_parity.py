"""One bounded, opt-in same-fixture FST/GHW settled-value checkpoint."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from cocotb_makefile_creator import create_neutral_cocotb_makefile
from neutral_input import load_inspector_inputs

SV_CORE = '''\
module parity_core(input logic clk, rst, input logic [7:0] data_in,
                   output logic [7:0] data_out);
  logic [7:0] internal_word;
  logic [7:0] words [0:1];
  always_ff @(posedge clk) begin
    if (rst) begin
      internal_word <= 8'h00;
      words[0] <= 8'h00;
      words[1] <= 8'h55;
    end else begin
      internal_word <= data_in;
      words[0] <= data_in;
      words[1] <= ~data_in;
    end
  end
  assign data_out = internal_word;
endmodule
'''
SV_WRAPPER = '''\
module processorci_top(input logic sys_clk, sys_rst,
                       input logic [7:0] data_in, output logic [7:0] data_out);
  parity_core u_core (.clk(sys_clk), .rst(sys_rst),
                      .data_in(data_in), .data_out(data_out));
endmodule
'''
VHDL_CORE = '''\
library ieee;
use ieee.std_logic_1164.all;
entity parity_core is
  port (clk, rst : in std_logic; data_in : in std_logic_vector(7 downto 0);
        data_out : out std_logic_vector(7 downto 0));
end entity;
architecture rtl of parity_core is
  type word_array is array (0 to 1) of std_logic_vector(7 downto 0);
  signal internal_word : std_logic_vector(7 downto 0);
  signal words : word_array;
  signal sentinel : std_logic_vector(7 downto 0);
begin
  process(clk) begin
    if rising_edge(clk) then
      if rst = '1' then
        internal_word <= x"00";
        words(0) <= x"00";
        words(1) <= x"55";
      else
        internal_word <= data_in;
        words(0) <= data_in;
        words(1) <= not data_in;
      end if;
    end if;
  end process;
  data_out <= internal_word;
end architecture;
'''
VHDL_WRAPPER = '''\
library ieee;
use ieee.std_logic_1164.all;
entity processorci_top is
  port (sys_clk, sys_rst : in std_logic;
        data_in : in std_logic_vector(7 downto 0);
        data_out : out std_logic_vector(7 downto 0));
end entity;
architecture rtl of processorci_top is
begin
  u_core : entity work.parity_core
    port map (clk => sys_clk, rst => sys_rst,
              data_in => data_in, data_out => data_out);
end architecture;
'''
COCOTB_TEST = '''\
import cocotb
from cocotb.triggers import Timer, ReadOnly
from cocotb.utils import get_sim_time

@cocotb.test()
async def parity(dut):
    dut.sys_clk.value = 0
    dut.sys_rst.value = 1
    dut.data_in.value = 0
    await Timer(5, unit='ns')
    dut.sys_clk.value = 1
    await ReadOnly()
    assert int(get_sim_time(unit='ps')) == 5000
    assert int(dut.sys_clk.value) == 1
    assert int(dut.sys_rst.value) == 1
    assert int(dut.data_in.value) == 0
    assert int(dut.data_out.value) == 0
    dut._log.info('CHECK reset time=5000 clk=1 rst=1 in=00000000 out=00000000 internal=00000000 word0=00000000 word1=01010101')
    await Timer(5, unit='ns')
    dut.sys_clk.value = 0
    dut.sys_rst.value = 0
    dut.data_in.value = 0xA3
    await Timer(5, unit='ns')
    dut.sys_clk.value = 1
    await ReadOnly()
    assert int(get_sim_time(unit='ps')) == 15000
    assert int(dut.sys_clk.value) == 1
    assert int(dut.sys_rst.value) == 0
    assert int(dut.data_in.value) == 0xA3
    assert int(dut.data_out.value) == 0xA3
    dut._log.info('CHECK free time=15000 clk=1 rst=0 in=10100011 out=10100011 internal=10100011 word0=10100011 word1=01011100')
'''
EXPECTED = {
    5000: {'sys_clk': '1', 'sys_rst': '1', 'data_in': '00000000', 'data_out': '00000000',
           'internal_word': '00000000', 'words[0]': '00000000', 'words[1]': '01010101'},
    15000: {'sys_clk': '1', 'sys_rst': '0', 'data_in': '10100011', 'data_out': '10100011',
            'internal_word': '10100011', 'words[0]': '10100011', 'words[1]': '01011100'},
}


def _hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _launcher(real, log, folder):
    path = folder / ('capture-' + Path(real).name)
    path.write_text(f'#!{sys.executable}\nimport json, os, sys\n'
                    f'with open({str(log)!r}, "a") as f: f.write(json.dumps(sys.argv[1:]) + "\\n")\n'
                    f'os.execv({real!r}, [{real!r}, *sys.argv[1:]])\n')
    path.chmod(0o755)
    return path


def _fixture(root, frontend):
    root.mkdir()
    wrappers = root / 'wrappers'
    wrappers.mkdir()
    if frontend == 'verilator':
        core, wrapper, source, wrapname = SV_CORE, SV_WRAPPER, 'parity_core.sv', 'parity_wrapper.sv'
        internal = wrappers / 'internal'
        internal.mkdir()
        for name in ('ahblite_to_wishbone', 'axi4lite_to_wishbone', 'axi4_to_wishbone'):
            (internal / (name + '.sv')).write_text(f'module {name}; endmodule\n')
        (internal / 'memory.hex').write_text('00000013\n')
    else:
        core, wrapper, source, wrapname = VHDL_CORE, VHDL_WRAPPER, 'parity_core.vhd', 'parity_wrapper.vhdl'
    (root / source).write_text(core)
    (wrappers / wrapname).write_text(wrapper)
    (root / 'm2_parity.py').write_text(COCOTB_TEST)
    doc = {'kind': 'core-config', 'schema_version': '1.1.0', 'config_key': 'parity',
           'name': 'Parity', 'folder': 'parity', 'repository': 'https://example.invalid/parity',
           'source_revision': 'abc123', 'source_sets': {'files': [source]},
           'elaboration': {'top': 'parity_core'}}
    if frontend == 'verilator':
        doc['tool_options'] = {'simulation': {'flags': {'verilator': ['--trace-fst']}}}
    (root / 'parity.json').write_text(json.dumps(doc, sort_keys=True) + '\n')
    return wrappers, {n: _hash(p) for n, p in {'source': root / source, 'wrapper': wrappers / wrapname,
                                                   'config': root / 'parity.json', 'cocotb': root / 'm2_parity.py'}.items()}


def _run(root, frontend, env):
    wrappers, hashes = _fixture(root, frontend)
    scratch = root / 'scratch'
    scratch.mkdir()
    real = '/usr/bin/' + frontend
    argv_log = scratch / 'argv.jsonl'
    inputs = load_inspector_inputs(root / 'parity.json', source_root=root,
                                   source_revision='abc123', frontend=frontend,
                                   frontend_version=('5.054' if frontend == 'verilator' else '6.0.0'),
                                   defaults={'timeout_seconds': 30})
    makefile = create_neutral_cocotb_makefile(
        inputs, str(wrappers), str(root / 'out'), str(root), False,
        frontend_path=_launcher(real, argv_log, scratch), cocotb_name='m2_parity',
        makefile_path=scratch / 'Makefile')
    make_hash = _hash(makefile)
    args = ['make', '-f', makefile, 'regression',
            'SIM_ARGS=' + ('--trace' if frontend == 'verilator' else '--wave=trace.ghw'),
            'COCOTB_HDL_TIMEUNIT=1ns', 'COCOTB_HDL_TIMEPRECISION=1ps',
            f'COCOTB_RESULTS_FILE={scratch / "cocotb.xml"}']
    start = time.monotonic()
    proc = subprocess.run(args, cwd=scratch, env={**env, 'PYTHONPATH': str(root)},
                          capture_output=True, text=True, timeout=90)
    seconds = time.monotonic() - start
    (scratch / 'run.log').write_text(proc.stdout + proc.stderr)
    assert proc.returncode == 0, (frontend, proc.stdout[-6000:], proc.stderr[-2000:])
    assert _hash(makefile) == make_hash
    assert 'Initialized cocotb v2.1.0' in proc.stdout
    tree = ET.parse(scratch / 'cocotb.xml')
    cases = list(tree.iter('testcase'))
    assert len(cases) == 1 and cases[0].find('failure') is None and cases[0].find('error') is None
    assert all(f'CHECK {tag} time={t}' in proc.stdout for tag, t in [('reset', 5000), ('free', 15000)])
    argv = [json.loads(line) for line in argv_log.read_text().splitlines()]
    if frontend == 'verilator':
        assert any('-cc' in cmd and cmd.count('--trace-fst') == 1 for cmd in argv)
    else:
        assert any('-r' in cmd and '--time-resolution=ps' in cmd and '--wave=trace.ghw' in cmd for cmd in argv), argv
    trace = scratch / ('dump.fst' if frontend == 'verilator' else 'trace.ghw')
    assert trace.is_file() and trace.stat().st_size > 0
    return {'frontend': frontend, 'run_argv': args, 'frontend_argv': argv, 'returncode': proc.returncode,
            'seconds': seconds, 'hashes': hashes, 'makefile_sha256': make_hash,
            'xml': {'tests': len(cases), 'failures': 0, 'errors': 0},
            'trace': {'path': str(trace), 'bytes': trace.stat().st_size, 'sha256': _hash(trace)},
            'scratch': scratch, 'trace_path': trace}


def _reader(args, timeout=20):
    start = time.monotonic()
    proc = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    return proc, time.monotonic() - start


def _vcd(vcd):
    timescale = re.search(r'\$timescale\s+(\d+)\s*(fs|ps|ns)\s+\$end', vcd)
    assert timescale is not None
    factor = {'fs': .001, 'ps': 1, 'ns': 1000}[timescale.group(2)] * int(timescale.group(1))
    assert factor == 1
    stack, declarations, events, tick = [], {}, [], 0
    for line in vcd.splitlines():
        line = line.strip()
        if line.startswith('$scope '): stack.append(line.split()[2])
        elif line.startswith('$upscope '): stack.pop()
        elif line.startswith('$var '):
            fields = line.split()
            declarations['.'.join([*stack, fields[4]])] = (fields[3], int(fields[2]))
        elif line.startswith('#'): tick = int(line[1:])
        elif re.fullmatch(r'[01xXzZ][^\s]+', line): events.append((tick, line[1:], line[0]))
        elif re.fullmatch(r'b[01xXzZ]+\s+\S+', line):
            bits, ident = line[1:].split()
            events.append((tick, ident, bits))
    result = {}
    for field in EXPECTED[5000]:
        path = ('processorci_top.' + field if field.startswith(('sys_', 'data_'))
                else 'processorci_top.u_core.words.' + field if field.startswith('words[')
                else 'processorci_top.u_core.' + field)
        matches = [(p, v) for p, v in declarations.items() if p == path]
        if len(matches) != 1:
            result[field] = {'status': 'unresolved', 'reason': 'path missing or ambiguous', 'matches': matches}
            continue
        ident, width = matches[0][1]
        if width != len(EXPECTED[5000][field]):
            result[field] = {'status': 'unresolved', 'reason': 'width mismatch', 'width': width}
            continue
        values = {}
        for t in EXPECTED:
            previous = [value for et, eid, value in events if eid == ident and et <= t]
            values[t] = previous[-1].zfill(width) if previous else None
        result[field] = {'status': 'resolved', 'path': path, 'id': ident, 'width': width, 'values': values}
    return result, {'timescale': timescale.group(0), 'declarations': declarations}


def _ghw(hierarchy, timed):
    # The GHW type and element span establish each bit's source index. Values
    # alone are never used to choose a signal or an array element.
    specs = {'sys_clk': ('/processorci_top/sys_clk', 1),
             'sys_rst': ('/processorci_top/sys_rst', 1),
             'data_in': ('/processorci_top/data_in', 8),
             'data_out': ('/processorci_top/data_out', 8),
             'internal_word': ('/processorci_top/u_core/internal_word', 8),
             'words[0]': ('/processorci_top/u_core/words', 16),
             'words[1]': ('/processorci_top/u_core/words', 16),
             'sentinel': ('/processorci_top/u_core/sentinel', 8)}
    array_type_ok = ('type word_array is array (integer range <>) of std_ulogic_vector (7 downto 0);' in hierarchy
                     and 'subtype word_array is word_array (0 to 1);' in hierarchy)
    spans = {}
    for field, (path, width) in specs.items():
        pattern = rf'(?m)^\s*(?:port-in|port-out|signal)\s+{re.escape(path)}:\s*[^:]+:\s*#(\d+)(?:-#(\d+))?\s*$'
        found = re.findall(pattern, hierarchy)
        if len(found) == 1 and (not field.startswith('words[') or array_type_ok):
            first, last = int(found[0][0]), int(found[0][1] or found[0][0])
            if last - first + 1 == width:
                spans[field] = list(range(first, last + 1))
    result = {}
    sections = re.split(r'(?=^Time is \d+ fs\s*$)', timed, flags=re.M)
    for field, (path, _) in specs.items():
        if field not in spans:
            result[field] = {'status': 'unresolved', 'reason': 'missing/ambiguous hierarchy span or width', 'path': path}
            continue
        ids = spans[field]
        if field == 'words[0]': ids = ids[:8]
        if field == 'words[1]': ids = ids[8:]
        values = {}
        for t in EXPECTED:
            candidates = [s for s in sections if re.match(rf'^Time is {t} fs\s*$', s.splitlines()[0])]
            if len(candidates) != 1:
                values[t] = None
                continue
            found = {int(i): v for i, v in re.findall(r"(?m)^\s*#(\d+):\s*'([UX01ZWLH-])'", candidates[0])}
            values[t] = ''.join(found.get(i, '?') for i in ids)
        result[field] = {'status': 'resolved' if all(v is not None and '?' not in v for v in values.values()) else 'unresolved',
                         'path': path, 'ids': ids, 'width': len(ids), 'values': values}
    return result


@pytest.mark.skipif(os.environ.get('M2_CROSS_FORMAT') != '1', reason='bounded opt-in two-build checkpoint')
def test_m2_same_fixture_fst_ghw_parity(tmp_path):
    envdir = Path('/tmp/hdl4b-cocotb-2.1')
    assert subprocess.check_output([str(envdir / 'bin/cocotb-config'), '--version'], text=True).strip() == '2.1.0'
    assert subprocess.check_output([str(envdir / 'bin/python'), '-c', 'import cocotb; print(cocotb.__version__)'], text=True).strip() == '2.1.0'
    assert subprocess.check_output(['/usr/bin/verilator', '--version'], text=True).startswith('Verilator 5.054')
    assert subprocess.check_output(['/usr/bin/ghdl', '--version'], text=True).startswith('GHDL 6.0.0')
    paths = {name: shutil.which(name) for name in ('make', 'fst2vcd', 'ghwdump')}
    assert paths['fst2vcd'] == '/usr/bin/fst2vcd' and paths['ghwdump'] == '/usr/bin/ghwdump'
    env = {**os.environ, 'PATH': str(envdir / 'bin') + os.pathsep + os.environ['PATH']}
    captures = [_run(tmp_path / name, name, env) for name in ('verilator', 'ghdl')]
    fst, ghw = captures
    converted, convert_seconds = _reader(['/usr/bin/fst2vcd', str(fst['trace_path'])])
    assert converted.returncode == 0
    vcd_path = fst['scratch'] / 'dump.vcd'
    vcd_path.write_text(converted.stdout)
    fst_values, vcd_meta = _vcd(converted.stdout)
    hierarchy, hierarchy_seconds = _reader(['/usr/bin/ghwdump', '-H', '-t', str(ghw['trace_path'])])
    timed, timed_seconds = _reader(['/usr/bin/ghwdump', '-H', '-T', '-s', str(ghw['trace_path'])])
    assert hierarchy.returncode == timed.returncode == 0
    ghw_values = _ghw(hierarchy.stdout, timed.stdout)
    # Refuse timed GHW parity when the captured invocation has no unique unit.
    run_commands = [a for a in ghw['frontend_argv'] if '-r' in a]
    assert len(run_commands) == 1 and run_commands[0].count('--time-resolution=ps') == 1
    def unit_from_argv(argv):
        units = [a for a in argv if a.startswith('--time-resolution=')]
        return units[0].split('=', 1)[1] if len(units) == 1 and units[0] == '--time-resolution=ps' else None
    assert unit_from_argv(run_commands[0]) == 'ps'
    assert unit_from_argv([a for a in run_commands[0] if not a.startswith('--time-resolution=')]) is None
    assert unit_from_argv([*run_commands[0], '--time-resolution=fs']) is None
    comparisons = {}
    for t, expected in EXPECTED.items():
        comparisons[t] = {}
        for field, wanted in expected.items():
            a, b = fst_values[field], ghw_values[field]
            actual_a = a.get('values', {}).get(t)
            actual_b = b.get('values', {}).get(t)
            status = 'equal' if a['status'] == b['status'] == 'resolved' and actual_a == actual_b == wanted else 'unresolved'
            comparisons[t][field] = {'status': status, 'expected': wanted, 'fst': actual_a, 'ghw': actual_b}
    report = {'tools': {'verilator': '/usr/bin/verilator', 'ghdl': '/usr/bin/ghdl',
                        'fst2vcd': paths['fst2vcd'], 'ghwdump': paths['ghwdump'],
                        'cocotb_config': str(envdir / 'bin/cocotb-config'), 'cocotb_version': '2.1.0'},
              'captures': [{k: v for k, v in c.items() if k not in ('scratch', 'trace_path')} for c in captures],
              'readers': {'fst2vcd': {'argv': ['/usr/bin/fst2vcd', str(fst['trace_path'])], 'returncode': converted.returncode, 'seconds': convert_seconds,
                                       'vcd_sha256': _hash(vcd_path), 'vcd_bytes': vcd_path.stat().st_size},
                          'ghwdump_hierarchy': {'argv': ['/usr/bin/ghwdump', '-H', '-t', str(ghw['trace_path'])], 'returncode': hierarchy.returncode, 'seconds': hierarchy_seconds},
                          'ghwdump_values': {'argv': ['/usr/bin/ghwdump', '-H', '-T', '-s', str(ghw['trace_path'])], 'returncode': timed.returncode, 'seconds': timed_seconds}},
              'vcd': vcd_meta, 'fst_fields': fst_values, 'ghw_fields': ghw_values,
              'comparisons': comparisons, 'sentinel': ghw_values['sentinel'],
              'ghw_unit_provenance': 'captured GHDL --time-resolution=ps argv; ghwdump suffix ignored',
              'phase_equivalence': 'unresolved'}
    report_path = tmp_path / 'checkpoint.json'
    report_path.write_text(json.dumps(report, indent=2, default=str) + '\n')
    print('M2_PARITY_REPORT=' + str(report_path))
    # A visibility failure is evidence, not an invitation to modify the fixture.
    assert all(item['status'] == 'equal' for row in comparisons.values() for item in row.values()), report_path
    assert all(v == 'UUUUUUUU' for v in ghw_values['sentinel']['values'].values()), report_path
