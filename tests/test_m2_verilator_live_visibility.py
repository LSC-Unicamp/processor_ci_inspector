"""Opt-in single Verilator run: live internal handles against same-run FST."""
import json
import os
from pathlib import Path
import re
import subprocess
import time
import xml.etree.ElementTree as ET

import pytest

from test_m2_cross_format_parity import (
    EXPECTED, _fixture, _hash, _launcher, create_neutral_cocotb_makefile,
    load_inspector_inputs,
)

LIVE_TEST = '''\
import json
import cocotb
from cocotb.triggers import Timer, ReadOnly
from cocotb.utils import get_sim_time

ORACLE = {
    5000: {'internal_word': '00000000', 'words[0]': '00000000', 'words[1]': '01010101'},
    15000: {'internal_word': '10100011', 'words[0]': '10100011', 'words[1]': '01011100'},
}

def find(parent, name):
    try:
        return getattr(parent, name), None
    except (AttributeError, KeyError, IndexError) as exc:
        return None, {'status': 'missing/unexposed', 'detail': str(exc)}
    except Exception as exc:
        return None, {'status': 'read error', 'detail': repr(exc)}

def sample(core, field):
    if core is None:
        return {'status': 'missing/unexposed', 'detail': 'u_core unavailable'}
    index = None
    indices = None
    if field.startswith('words['):
        array, error = find(core, 'words')
        if error: return error
        try:
            indices = list(array.range)
        except Exception as exc:
            return {'status': 'ambiguous index or width', 'path': array._path,
                    'detail': 'array range unavailable: ' + repr(exc)}
        if indices != [0, 1]:
            return {'status': 'ambiguous index or width', 'path': array._path,
                    'indices': indices}
        index = int(field[6])
        try:
            handle = array[index]
        except (AttributeError, KeyError, IndexError) as exc:
            return {'status': 'missing/unexposed', 'path': array._path,
                    'indices': indices, 'detail': str(exc)}
        except Exception as exc:
            return {'status': 'read error', 'path': array._path,
                    'indices': indices, 'detail': repr(exc)}
    else:
        handle, error = find(core, field)
        if error: return error
    path = handle._path
    try:
        bits = str(handle.value).upper()
    except Exception as exc:
        return {'status': 'read error', 'path': path, 'indices': indices,
                'index': index, 'detail': repr(exc)}
    try:
        declared_width = len(handle)
    except Exception:
        declared_width = None
    record = {'path': path, 'bits': bits, 'declared_width': declared_width,
              'bit_count': len(bits), 'indices': indices, 'index': index}
    if declared_width != 8 or len(bits) != 8 or any(bit not in '01XZ' for bit in bits):
        return {'status': 'ambiguous index or width', **record}
    return {'status': 'visible with exact bits', **record}

async def checkpoint(dut, expected_time, rst, data):
    await ReadOnly()
    now = int(get_sim_time(unit='ps'))
    ports = {name: str(getattr(dut, name).value).upper()
             for name in ('sys_clk', 'sys_rst', 'data_in', 'data_out')}
    assert now == expected_time
    assert ports == {'sys_clk': '1', 'sys_rst': str(rst),
                     'data_in': f'{data:08b}', 'data_out': f'{data:08b}'}
    core, error = find(dut, 'u_core')
    fields = {name: sample(core, name) for name in ORACLE[now]}
    record = {'time_ps': now, 'phase': 'ReadOnly', 'top_ports': ports,
              'core_path': core._path if core is not None else None,
              'core_error': error, 'fields': fields}
    dut._log.info('M2_VERILATOR_LIVE_JSON=' + json.dumps(record, sort_keys=True))
    for name, item in fields.items():
        if item['status'] == 'visible with exact bits':
            assert item['bits'] == ORACLE[now][name], (name, item)

@cocotb.test()
async def live_visibility(dut):
    dut.sys_clk.value = 0
    dut.sys_rst.value = 1
    dut.data_in.value = 0
    await Timer(5, unit='ns')
    dut.sys_clk.value = 1
    await checkpoint(dut, 5000, 1, 0)
    await Timer(5, unit='ns')
    dut.sys_clk.value = 0
    dut.sys_rst.value = 0
    dut.data_in.value = 0xA3
    await Timer(5, unit='ns')
    dut.sys_clk.value = 1
    await checkpoint(dut, 15000, 0, 0xA3)
'''

FIELDS = {
    'internal_word': 'processorci_top.u_core.internal_word',
    'words[0]': 'processorci_top.u_core.words.words[0]',
    'words[1]': 'processorci_top.u_core.words.words[1]',
}


def _strict_vcd(vcd):
    scales = re.findall(r'\$timescale\s+(\d+)\s*(fs|ps|ns)\s+\$end', vcd)
    assert scales == [('1', 'ps')], scales
    stack, declarations, events, tick = [], [], [], 0
    for raw in vcd.splitlines():
        line = raw.strip()
        if line.startswith('$scope '):
            stack.append(line.split()[2])
        elif line.startswith('$upscope '):
            assert stack
            stack.pop()
        elif line.startswith('$var '):
            parts = line.split()
            assert len(parts) >= 6 and parts[-1] == '$end', line
            declarations.append({'path': '.'.join([*stack, parts[4]]),
                                 'id': parts[3], 'width': int(parts[2]),
                                 'range': parts[5] if len(parts) > 6 else None})
        elif line.startswith('#'):
            tick = int(line[1:])
        elif re.fullmatch(r'[01xXzZ]\S+', line):
            events.append((tick, line[1:], line[0].upper()))
        elif re.fullmatch(r'b[01xXzZ]+\s+\S+', line):
            bits, ident = line[1:].split()
            events.append((tick, ident, bits.upper()))
    assert not stack
    selected = {}
    for field, path in FIELDS.items():
        matches = [decl for decl in declarations if decl['path'] == path]
        assert len(matches) == 1, (field, matches)
        decl = matches[0]
        assert decl['width'] == 8 and decl['range'] == '[7:0]', decl
        values = {}
        for t in EXPECTED:
            previous = [bits for when, ident, bits in events if ident == decl['id'] and when <= t]
            assert previous, (field, t)
            bits = previous[-1].zfill(8)
            assert len(bits) == 8, (field, bits)
            values[t] = {'bits': bits, 'known_mask': ''.join('1' if b in '01' else '0' for b in bits)}
        selected[field] = {**decl, 'values': values}
    assert len({item['id'] for item in selected.values()}) == len(selected), selected
    return {'timescale': '1ps', 'fields': selected}


@pytest.mark.skipif(os.environ.get('M2_VERILATOR_LIVE') != '1', reason='bounded opt-in Verilator checkpoint')
def test_m2_verilator_live_visibility(tmp_path):
    envdir = Path('/tmp/hdl4b-cocotb-2.1')
    python, config = envdir / 'bin/python', envdir / 'bin/cocotb-config'
    assert all(p.is_file() for p in (python, config, Path('/usr/bin/verilator'), Path('/usr/bin/fst2vcd')))
    assert subprocess.check_output([str(config), '--version'], text=True).strip() == '2.1.0'
    assert subprocess.check_output([str(python), '-c', 'import cocotb; print(cocotb.__version__)'], text=True).strip() == '2.1.0'
    version = subprocess.check_output(['/usr/bin/verilator', '--version'], text=True).strip()
    assert version.startswith('Verilator 5.054'), version
    root = tmp_path / 'verilator'
    wrappers, hashes = _fixture(root, 'verilator')
    assert hashes['source'] == 'c5ae5537ca8eebc339b1058ccc6719a87efe3c02a5c64b3d386e3b2fbd510baf'
    assert hashes['wrapper'] == '942c262e5d7090213f904edc7d6336669886969f3c1b62fb8cd7490a76cdc827'
    assert hashes['config'] == '01ca1e33fe490e178f4abb113d472509060f35df8f6185ac89894314c04bdff3'
    (root / 'm2_parity.py').write_text(LIVE_TEST)
    hashes['cocotb'] = _hash(root / 'm2_parity.py')
    scratch = root / 'scratch'
    scratch.mkdir()
    argv_log = scratch / 'argv.jsonl'
    inputs = load_inspector_inputs(root / 'parity.json', source_root=root,
                                   source_revision='abc123', frontend='verilator',
                                   frontend_version='5.054', defaults={'timeout_seconds': 30})
    makefile = create_neutral_cocotb_makefile(
        inputs, str(wrappers), str(root / 'out'), str(root), False,
        frontend_path=_launcher('/usr/bin/verilator', argv_log, scratch),
        cocotb_name='m2_parity', makefile_path=scratch / 'Makefile')
    make_hash = _hash(makefile)
    command = ['make', '-f', str(makefile), 'regression', 'SIM_ARGS=--trace',
               'COCOTB_HDL_TIMEUNIT=1ns', 'COCOTB_HDL_TIMEPRECISION=1ps',
               f'COCOTB_RESULTS_FILE={scratch / "cocotb.xml"}']
    started = time.monotonic()
    proc = subprocess.run(command, cwd=scratch,
                          env={**os.environ, 'PATH': str(envdir / 'bin') + os.pathsep + os.environ['PATH'],
                               'PYTHONPATH': str(root)}, capture_output=True, text=True, timeout=90)
    seconds = time.monotonic() - started
    log = proc.stdout + proc.stderr
    (scratch / 'run.log').write_text(log)
    argv = [json.loads(line) for line in argv_log.read_text().splitlines()] if argv_log.exists() else []
    compiles = [line for line in argv if '-cc' in line]
    trace = scratch / 'dump.fst'
    live = [json.loads(line.split('M2_VERILATOR_LIVE_JSON=', 1)[1]) for line in log.splitlines()
            if 'M2_VERILATOR_LIVE_JSON=' in line]
    xml = None
    if (scratch / 'cocotb.xml').exists():
        tree = ET.parse(scratch / 'cocotb.xml')
        xml = {'tests': len(list(tree.iter('testcase'))),
               'failures': len(list(tree.iter('failure'))), 'errors': len(list(tree.iter('error'))),
               'text': (scratch / 'cocotb.xml').read_text()}
    report = {'tools': {'verilator': '/usr/bin/verilator', 'version': version,
                        'fst2vcd': '/usr/bin/fst2vcd', 'python': str(python),
                        'cocotb_config': str(config), 'cocotb_version': '2.1.0'},
              'command': command, 'frontend_argv': argv, 'returncode': proc.returncode,
              'duration_seconds': seconds, 'hashes': hashes, 'makefile_sha256': make_hash,
              'xml': xml, 'live': live, 'trace': None, 'vcd': None,
              'comparisons': {}, 'limits': ['FST unknown masks unproved', 'source alias identity unproved',
                                            'delta/ReadOnly phase equivalence unproved',
                                            'production reader and fallback unselected']}
    if trace.is_file():
        report['trace'] = {'bytes': trace.stat().st_size, 'sha256': _hash(trace)}
    if trace.is_file() and trace.stat().st_size:
        reader_argv = ['/usr/bin/fst2vcd', str(trace)]
        converted = subprocess.run(reader_argv, capture_output=True, text=True, timeout=20)
        report['reader'] = {'argv': reader_argv, 'returncode': converted.returncode}
        if converted.returncode == 0:
            vcd_path = scratch / 'dump.vcd'
            vcd_path.write_text(converted.stdout)
            report['vcd'] = {'bytes': vcd_path.stat().st_size, 'sha256': _hash(vcd_path)}
            report['waveform'] = _strict_vcd(converted.stdout)
            if [row['time_ps'] for row in live] == [5000, 15000]:
                for row in live:
                    tick = row['time_ps']
                    report['comparisons'][tick] = {}
                    for field, sample in row['fields'].items():
                        wave = report['waveform']['fields'][field]
                        path = 'processorci_top.u_core.' + field
                        identity = (sample['status'] == 'visible with exact bits'
                                    and sample.get('path') == path
                                    and sample.get('declared_width') == wave['width'] == 8
                                    and (field == 'internal_word' or
                                         (sample.get('indices') == [0, 1] and
                                          sample.get('index') == int(field[6]))))
                        value = wave['values'][tick]
                        report['comparisons'][tick][field] = {
                            'identity_verified': identity, 'live': sample.get('bits'),
                            'fst': value['bits'], 'fst_known_mask': value['known_mask'],
                            'agreement': sample.get('bits') == value['bits'] if identity else None}
    report_path = tmp_path / 'checkpoint.json'
    report_path.write_text(json.dumps(report, indent=2) + '\n')
    print('M2_VERILATOR_LIVE_REPORT=' + str(report_path))
    assert _hash(makefile) == make_hash, report_path
    assert len(compiles) == 1 and compiles[0].count('--trace-fst') == 1, report_path
    assert all(flag in compiles[0] for flag in ('--vpi', '--public-flat-rw', '--trace-structs', '--trace-underscore')), report_path
    assert proc.returncode == 0 and 'Initialized cocotb v2.1.0' in log, report_path
    assert xml and xml['tests'] == 1 and xml['failures'] == xml['errors'] == 0, report_path
    assert report['trace'] and report['trace']['bytes'] > 0 and report['vcd'], report_path
    assert [row['time_ps'] for row in live] == [5000, 15000], report_path
    for tick, fields in report['comparisons'].items():
        for field, result in fields.items():
            assert result['fst'] == EXPECTED[tick][field], report_path
            assert result['fst_known_mask'] == '11111111', report_path
            if live[0 if tick == 5000 else 1]['fields'][field]['status'] == 'visible with exact bits':
                assert result['identity_verified'] and result['agreement'] is True, report_path
