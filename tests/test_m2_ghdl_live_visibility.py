"""Opt-in, single-run GHDL live internal versus settled GHW checkpoint."""
import json
import os
from pathlib import Path
import subprocess
import time
import xml.etree.ElementTree as ET

import pytest

from test_m2_cross_format_parity import (
    EXPECTED, _fixture, _ghw, _hash,
    _launcher, _reader, create_neutral_cocotb_makefile, load_inspector_inputs,
)


LIVE_TEST = '''\
import json
import cocotb
from cocotb.triggers import Timer, ReadOnly
from cocotb.utils import get_sim_time

ORACLE = {
    5000: {'internal_word': '00000000', 'words[0]': '00000000',
           'words[1]': '01010101', 'sentinel': 'UUUUUUUU'},
    15000: {'internal_word': '10100011', 'words[0]': '10100011',
            'words[1]': '01011100', 'sentinel': 'UUUUUUUU'},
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
                    'detail': repr(exc)}
    else:
        handle, error = find(core, field)
        if error: return error
        indices = None
    path = handle._path
    try:
        bits = str(handle.value).upper()
    except Exception as exc:
        return {'status': 'read error', 'path': path, 'detail': repr(exc)}
    if len(bits) != 8 or any(bit not in 'UX01ZWLH-' for bit in bits):
        return {'status': 'ambiguous index or width', 'path': path, 'bits': bits,
                'width': len(bits), 'indices': indices}
    return {'status': 'visible with exact bits', 'path': path, 'bits': bits,
            'width': 8, 'indices': indices}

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

async def checkpoint(dut, expected_time, rst, data):
    await ReadOnly()
    actual_time = int(get_sim_time(unit='ps'))
    ports = {name: str(getattr(dut, name).value).upper()
             for name in ('sys_clk', 'sys_rst', 'data_in', 'data_out')}
    assert actual_time == expected_time
    assert ports == {'sys_clk': '1', 'sys_rst': str(rst),
                     'data_in': f'{data:08b}', 'data_out': f'{data:08b}'}
    core, core_error = find(dut, 'u_core')
    fields = {name: sample(core, name) for name in ORACLE[expected_time]}
    record = {'phase': 'ReadOnly', 'time_ps': actual_time, 'top_ports': ports,
              'core_path': core._path if core is not None else None,
              'core_error': core_error, 'fields': fields}
    dut._log.info('M2_LIVE_JSON=' + json.dumps(record, sort_keys=True))
    for name, item in fields.items():
        if item['status'] == 'visible with exact bits':
            assert item['bits'] == ORACLE[expected_time][name], (name, item)
'''


def _unit_from_argv(argv):
    units = [item.split('=', 1)[1] for item in argv
             if item.startswith('--time-resolution=')]
    return 'ps' if units == ['ps'] else None


@pytest.mark.skipif(os.environ.get('M2_GHDL_LIVE') != '1', reason='bounded opt-in GHDL checkpoint')
def test_m2_ghdl_live_visibility(tmp_path):
    envdir = Path('/tmp/hdl4b-cocotb-2.1')
    python = envdir / 'bin/python'
    config = envdir / 'bin/cocotb-config'
    assert subprocess.check_output([str(config), '--version'], text=True).strip() == '2.1.0'
    assert subprocess.check_output([str(python), '-c', 'import cocotb; print(cocotb.__version__)'], text=True).strip() == '2.1.0'
    assert subprocess.check_output(['/usr/bin/ghdl', '--version'], text=True).startswith('GHDL 6.0.0')
    assert Path('/usr/bin/ghwdump').is_file()
    root = tmp_path / 'ghdl'
    wrappers, hashes = _fixture(root, 'ghdl')
    assert hashes['source'] == '34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0'
    assert hashes['wrapper'] == 'f6e9da8e0522937d504606e5273360d8b85b9ba11d5c7e6fee5608533fb15284'
    assert hashes['config'] == '8f5ac0230bcca793d2b7994a1f2220bc762e1006178cb930ded0c6864d2e154a'
    (root / 'm2_parity.py').write_text(LIVE_TEST)
    hashes['cocotb'] = _hash(root / 'm2_parity.py')
    scratch = root / 'scratch'
    scratch.mkdir()
    argv_log = scratch / 'argv.jsonl'
    inputs = load_inspector_inputs(root / 'parity.json', source_root=root,
                                   source_revision='abc123', frontend='ghdl',
                                   frontend_version='6.0.0', defaults={'timeout_seconds': 30})
    makefile = create_neutral_cocotb_makefile(
        inputs, str(wrappers), str(root / 'out'), str(root), False,
        frontend_path=_launcher('/usr/bin/ghdl', argv_log, scratch),
        cocotb_name='m2_parity', makefile_path=scratch / 'Makefile')
    make_hash = _hash(makefile)
    command = ['make', '-f', str(makefile), 'regression', 'SIM_ARGS=--wave=trace.ghw',
               'COCOTB_HDL_TIMEUNIT=1ns', 'COCOTB_HDL_TIMEPRECISION=1ps',
               f'COCOTB_RESULTS_FILE={scratch / "cocotb.xml"}']
    started = time.monotonic()
    proc = subprocess.run(command, cwd=scratch,
                          env={**os.environ, 'PATH': str(envdir / 'bin') + os.pathsep + os.environ['PATH'],
                               'PYTHONPATH': str(root)}, capture_output=True, text=True, timeout=90)
    duration = time.monotonic() - started
    log = proc.stdout + proc.stderr
    (scratch / 'run.log').write_text(log)
    trace = scratch / 'trace.ghw'
    assert trace.is_file() and trace.stat().st_size > 0, log[-6000:]
    hierarchy, hierarchy_seconds = _reader(['/usr/bin/ghwdump', '-H', '-t', str(trace)])
    timed, timed_seconds = _reader(['/usr/bin/ghwdump', '-H', '-T', '-s', str(trace)])
    assert hierarchy.returncode == timed.returncode == 0
    ghw = _ghw(hierarchy.stdout, timed.stdout)
    argv = [json.loads(line) for line in argv_log.read_text().splitlines()]
    runs = [line for line in argv if '-r' in line]
    assert len(runs) == 1 and _unit_from_argv(runs[0]) == 'ps'
    assert _unit_from_argv([a for a in runs[0] if not a.startswith('--time-resolution=')]) is None
    assert _unit_from_argv([*runs[0], '--time-resolution=fs']) is None
    live = [json.loads(line.split('M2_LIVE_JSON=', 1)[1]) for line in log.splitlines()
            if 'M2_LIVE_JSON=' in line]
    assert [row['time_ps'] for row in live] == [5000, 15000], log[-6000:]
    comparisons = {}
    for row in live:
        tick = row['time_ps']
        comparisons[tick] = {}
        for field, sample in row['fields'].items():
            wave = ghw[field]
            actual = wave.get('values', {}).get(tick)
            expected_live_path = ('processorci_top.u_core.' + field)
            expected_wave_path = '/processorci_top/u_core/' + (
                'words' if field.startswith('words[') else field)
            identity = (wave['status'] == 'resolved' and wave['width'] == 8
                        and wave['path'] == expected_wave_path
                        and sample.get('path') == expected_live_path)
            if field.startswith('words['):
                identity = identity and sample.get('indices') == [0, 1]
            comparisons[tick][field] = {
                'identity_verified': identity, 'live': sample.get('bits'),
                'ghw': actual, 'known_mask': ''.join('1' if c in '01' else '0' for c in (actual or '')),
                'agreement': actual == sample.get('bits') if identity and sample['status'] == 'visible with exact bits' else None}
    tree = ET.parse(scratch / 'cocotb.xml')
    cases = list(tree.iter('testcase'))
    report = {'command': command, 'ghdl_argv': argv, 'duration_seconds': duration,
              'returncode': proc.returncode, 'hashes': hashes, 'makefile_sha256': make_hash,
              'trace': {'bytes': trace.stat().st_size, 'sha256': _hash(trace)},
              'xml': {'tests': len(cases), 'failures': len(list(tree.iter('failure'))),
                      'errors': len(list(tree.iter('error')))},
              'readers': {'hierarchy_seconds': hierarchy_seconds, 'values_seconds': timed_seconds},
              'unit': 'ps from captured ghdl -r argv; ghwdump fs suffix ignored',
              'metadata_negative': 'missing and conflicting flags rejected',
              'live': live, 'ghw': ghw, 'comparisons': comparisons}
    report_path = tmp_path / 'checkpoint.json'
    report_path.write_text(json.dumps(report, indent=2, default=str) + '\n')
    print('M2_GHDL_LIVE_REPORT=' + str(report_path))
    assert _hash(makefile) == make_hash
    assert proc.returncode == 0 and 'Initialized cocotb v2.1.0' in log, report_path
    assert len(cases) == 1 and report['xml']['failures'] == report['xml']['errors'] == 0, report_path
    for field in ('internal_word', 'words[0]', 'words[1]', 'sentinel'):
        for tick in (5000, 15000):
            assert ghw[field]['values'][tick] == (EXPECTED[tick].get(field) or 'UUUUUUUU'), report_path
            item = comparisons[tick][field]
            if live[0 if tick == 5000 else 1]['fields'][field]['status'] == 'visible with exact bits':
                assert item['identity_verified'], report_path
                assert item['agreement'] is True, report_path
