"""One opt-in, bounded native NVC FST visibility measurement."""

import hashlib
import json
import os
import re
import resource
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from cocotb_makefile_creator import create_neutral_cocotb_makefile
from neutral_input import load_inspector_inputs
from test_m2_cross_format_parity import VHDL_CORE, VHDL_WRAPPER, EXPECTED

PINS = {
    'nvc': 'd3aa823ab66419f6a962c51a4a06f9e061f4800db104ff479ccd6d38e2567ea0',
    'fst2vcd': '727e1d46c9e0163a2e9fe393dfaab5b73f13915d98d433ffbfc3456ba678c622',
    'source': '34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0',
    'wrapper': 'f6e9da8e0522937d504606e5273360d8b85b9ba11d5c7e6fee5608533fb15284',
    'config': '8f5ac0230bcca793d2b7994a1f2220bc762e1006178cb930ded0c6864d2e154a',
}
CASE = '''\
import cocotb
from cocotb.triggers import Timer, ReadOnly
from cocotb.utils import get_sim_time

@cocotb.test()
async def observe(dut):
    dut.sys_clk.value = 0
    dut.sys_rst.value = 1
    dut.data_in.value = 0
    await Timer(5, unit='ns')
    dut.sys_clk.value = 1
    await ReadOnly()
    assert int(get_sim_time(unit='ps')) == 5000
    assert (int(dut.sys_clk.value), int(dut.sys_rst.value),
            int(dut.data_in.value), int(dut.data_out.value)) == (1, 1, 0, 0)
    dut._log.info('CHECK reset time=5000')
    await Timer(5, unit='ns')
    dut.sys_clk.value = 0
    dut.sys_rst.value = 0
    dut.data_in.value = 0xA3
    await Timer(5, unit='ns')
    dut.sys_clk.value = 1
    await ReadOnly()
    assert int(get_sim_time(unit='ps')) == 15000
    assert (int(dut.sys_clk.value), int(dut.sys_rst.value),
            int(dut.data_in.value), int(dut.data_out.value)) == (1, 0, 0xA3, 0xA3)
    dut._log.info('CHECK free time=15000')
'''


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_hash(path):
    return sha(Path(path).read_bytes())


def selected_value(declarations, events, path, timestamp, width, scale_fs, expected_id=None):
    """Resolve one exact VCD path and time; never turn ambiguity into zero."""
    matches = [d for d in declarations if d['path'] == path]
    if not matches:
        return {'status': 'unresolved', 'reason': 'missing path'}
    if len(matches) != 1:
        return {'status': 'unresolved', 'reason': 'duplicate path'}
    declaration = matches[0]
    ident = declaration['id']
    if expected_id is not None and ident != expected_id:
        return {'status': 'unresolved', 'reason': 'changed ID'}
    if any(d['id'] == ident and d['path'] != path for d in declarations):
        return {'status': 'unresolved', 'reason': 'duplicate ID'}
    if declaration['width'] != width:
        return {'status': 'unresolved', 'reason': 'width mismatch'}
    if scale_fs is None or (timestamp * 1000) % scale_fs:
        return {'status': 'unresolved', 'reason': 'unsupported timescale'}
    tick = timestamp * 1000 // scale_fs
    prior = [(t, bits) for t, eid, bits in events if eid == ident and t <= tick]
    if not prior:
        return {'status': 'unresolved', 'reason': 'missing value'}
    latest = max(t for t, _ in prior)
    values = {bits for t, bits in prior if t == latest}
    if len(values) != 1:
        return {'status': 'unresolved', 'reason': 'conflicting timestamp'}
    bits = next(iter(values))
    if not re.fullmatch(r'[01xXzZuUwWlLhH-]+', bits) or len(bits) > width:
        return {'status': 'unresolved', 'reason': 'malformed bits'}
    if any(c not in '01' for c in bits):
        return {'status': 'unresolved', 'reason': 'unknown bits', 'bits': bits}
    return {'status': 'resolved', 'bits': bits.zfill(width), 'id': ident,
            'path': path, 'range': declaration['range']}


def parse_vcd(data):
    text = data.decode('ascii')
    scales = re.findall(r'\$timescale\s+(\d+)\s*(fs|ps|ns)\s+\$end', text)
    if len(scales) != 1:
        return [], [], None, scales
    number, unit = scales[0]
    fs = int(number) * {'fs': 1, 'ps': 1000, 'ns': 1000000}[unit]
    scope, declarations, events, tick = [], [], [], 0
    for line in text.splitlines():
        line = line.strip()
        if line.startswith('$scope '):
            scope.append(line.split()[2])
        elif line.startswith('$upscope '):
            scope.pop()
        elif line.startswith('$var '):
            parts = line.split()
            if len(parts) >= 6:
                declarations.append({'path': '.'.join([*scope, parts[4]]),
                                     'id': parts[3], 'width': int(parts[2]),
                                     'range': ' '.join(parts[5:-1])})
        elif re.fullmatch(r'#\d+', line):
            tick = int(line[1:])
        elif re.fullmatch(r'[01xXzZ]\S+', line):
            events.append((tick, line[1:], line[0]))
        elif re.fullmatch(r'b\S+\s+\S+', line):
            bits, ident = line[1:].split()
            events.append((tick, ident, bits))
    return declarations, events, fs, scales


def assess_vcd(data):
    declarations, events, scale, scales = parse_vcd(data)
    meta = {'timescales': scales, 'scale_fs': scale,
            'declarations': declarations, 'event_count': len(events)}
    paths = {'sys_clk': 'processorci_top.sys_clk',
             'sys_rst': 'processorci_top.sys_rst',
             'data_in': 'processorci_top.data_in[7:0]',
             'data_out': 'processorci_top.data_out[7:0]',
             'internal_word': 'processorci_top.u_core.internal_word[7:0]',
             'words[0]': 'processorci_top.u_core.words[0][7:0]',
             'words[1]': 'processorci_top.u_core.words[1][7:0]',
             'sentinel': 'processorci_top.u_core.sentinel[7:0]'}
    fields = {}
    for field in [*EXPECTED[5000], 'sentinel']:
        fields[field] = {}
        for t in EXPECTED:
            result = selected_value(declarations, events, paths[field], t,
                8 if field == 'sentinel' else len(EXPECTED[t][field]), scale)
            if result['status'] == 'resolved' and field != 'sentinel':
                result['expected'] = EXPECTED[t][field]
                if result['bits'] != result['expected']:
                    result['status'], result['reason'] = 'unresolved', 'mismatched value'
            fields[field][str(t)] = result
    return meta, fields


def test_selected_value_negative_controls():
    d = [{'path': 'top.signal', 'id': '!', 'width': 8, 'range': '[7:0]'}]
    e = [(5000, '!', '10100011')]
    base = lambda ds=d, es=e, scale=1: selected_value(ds, es, 'top.signal', 5, 8, scale)
    assert base()['status'] == 'resolved'
    assert base([])['reason'] == 'missing path'
    assert base(d + d)['reason'] == 'duplicate path'
    assert base(d + [{'path': 'other', 'id': '!', 'width': 8, 'range': ''}])['reason'] == 'duplicate ID'
    assert selected_value(d, e, 'top.signal', 5, 8, 1, expected_id='?')['reason'] == 'changed ID'
    assert base(es=e + [(5000, '!', '00000000')])['reason'] == 'conflicting timestamp'
    assert base(scale=None)['reason'] == 'unsupported timescale'
    assert base(es=[(5000, '?', '10100011')])['reason'] == 'missing value'
    assert base(es=[(5000, '!', '10Q00011')])['reason'] == 'malformed bits'
    assert base(es=[(5000, '!', '10x00011')])['reason'] == 'unknown bits'
    assert parse_vcd(b'$timescale 1 ps $end\n$timescale 1 ns $end')[2] is None


@pytest.mark.skipif(os.environ.get('M2_NVC_FST') != '1', reason='one opt-in native NVC capture')
def test_m2_nvc_fst_feasibility(tmp_path):
    envdir = Path('/tmp/hdl4b-cocotb-2.1')
    versions = {'nvc': subprocess.check_output(['/usr/bin/nvc', '--version'], text=True).splitlines()[0],
                'cocotb_config': subprocess.check_output([str(envdir / 'bin/cocotb-config'), '--version'], text=True).strip(),
                'cocotb_python': subprocess.check_output([str(envdir / 'bin/python'), '-c',
                    'import cocotb; print(cocotb.__version__)'], text=True).strip()}
    assert versions == {'nvc': 'nvc 1.23.1 (Using LLVM 23.1.5)',
                        'cocotb_config': '2.1.0', 'cocotb_python': '2.1.0'}
    assert file_hash('/usr/bin/nvc') == PINS['nvc']
    assert file_hash('/usr/bin/fst2vcd') == PINS['fst2vcd']
    assert sha(VHDL_CORE.encode()) == PINS['source']
    assert sha(VHDL_WRAPPER.encode()) == PINS['wrapper']
    root = tmp_path / 'fixture'
    root.mkdir()
    wrappers = root / 'wrappers'
    wrappers.mkdir()
    source = root / 'parity_core.vhd'
    wrapper = wrappers / 'parity_wrapper.vhdl'
    source.write_text(VHDL_CORE)
    wrapper.write_text(VHDL_WRAPPER)
    (root / 'm2_nvc_case.py').write_text(CASE)
    config = root / 'parity.json'
    config.write_text(json.dumps({'kind': 'core-config', 'schema_version': '1.1.0',
        'config_key': 'parity', 'name': 'Parity', 'folder': 'parity',
        'repository': 'https://example.invalid/parity', 'source_revision': 'abc123',
        'source_sets': {'files': ['parity_core.vhd']},
        'elaboration': {'top': 'parity_core'}}, sort_keys=True) + '\n')
    assert (file_hash(source), file_hash(wrapper), file_hash(config)) == (
        PINS['source'], PINS['wrapper'], PINS['config'])
    scratch = root / 'scratch'
    scratch.mkdir()
    argv_log = scratch / 'argv.jsonl'
    launcher = scratch / 'capture-nvc'
    launcher.write_text(f'#!{sys.executable}\nimport json, os, sys\n'
        f'with open({str(argv_log)!r}, "a") as f: f.write(json.dumps(sys.argv[1:]) + "\\n")\n'
        "os.execv('/usr/bin/nvc', ['/usr/bin/nvc', *sys.argv[1:]])\n")
    launcher.chmod(0o755)
    inputs = load_inspector_inputs(config, source_root=root, source_revision='abc123',
        frontend='nvc', frontend_version='1.23.1', defaults={'timeout_seconds': 30})
    makefile = create_neutral_cocotb_makefile(inputs, str(wrappers), str(root / 'out'),
        str(root), False, frontend_path=launcher, cocotb_name='m2_nvc_case',
        makefile_path=scratch / 'Makefile')
    make_hash = file_hash(makefile)
    args = ['make', '-j1', '-f', str(makefile), 'regression',
        'SIM_ARGS=--format=fst --wave=trace.fst --dump-arrays=2',
        'COCOTB_HDL_TIMEUNIT=1ns', 'COCOTB_HDL_TIMEPRECISION=1ps',
        f'COCOTB_RESULTS_FILE={scratch / "cocotb.xml"}']
    start = time.monotonic()
    try:
        proc = subprocess.run(args, cwd=scratch,
            env={**os.environ, 'PATH': f'{envdir / "bin"}:{os.environ["PATH"]}',
                 'PYTHONPATH': str(root)}, capture_output=True, text=True, timeout=90)
        duration = time.monotonic() - start
    except subprocess.TimeoutExpired as exc:
        duration = time.monotonic() - start
        (scratch / 'run.log').write_bytes((exc.stdout or b'') + (exc.stderr or b''))
        pytest.fail(f'NVC run exceeded 90 seconds; evidence: {scratch}')
    (scratch / 'run.log').write_text(proc.stdout + proc.stderr)
    argv = [json.loads(line) for line in argv_log.read_text().splitlines()]
    analysed = [a for a in argv if '-a' in a]
    runs = [a for a in argv if '-r' in a]
    report = {'tools': versions, 'tool_sha256': {k: file_hash('/usr/bin/' + k) for k in ('nvc', 'fst2vcd')},
        'make_argv': args, 'frontend_argv': argv, 'makefile_sha256': make_hash,
        'source_sha256': file_hash(source), 'wrapper_sha256': file_hash(wrapper),
        'config_sha256': file_hash(config), 'case_sha256': file_hash(root / 'm2_nvc_case.py'),
        'duration_seconds': duration, 'returncode': proc.returncode,
        'log': str(scratch / 'run.log'), 'xml': str(scratch / 'cocotb.xml')}
    report_path = scratch / 'checkpoint.json'
    def save():
        report_path.write_text(json.dumps(report, indent=2) + '\n')
        print('M2_NVC_FST_REPORT=' + str(report_path))
    assert [a[a.index('-a') + 1] for a in analysed] == [str(source), str(wrapper)], (argv, report_path)
    assert len(runs) == 1 and '-e' in runs[0]
    run = runs[0]
    assert run.index('-e') < run.index('-r') < run.index('--load')
    assert all(run.count(flag) == 1 and run.index(flag) > run.index('-r') for flag in
        ('--format=fst', '--wave=trace.fst', '--dump-arrays=2')), run
    assert file_hash(makefile) == make_hash
    if proc.returncode:
        report['first_error'] = next((s for s in (proc.stdout + proc.stderr).splitlines()
            if re.search(r'error|fail|unknown|invalid', s, re.I)), 'nonzero exit without error line')
        save()
        pytest.fail(f'NVC route failed: {report["first_error"]}; {report_path}')
    assert 'Initialized cocotb v2.1.0' in proc.stdout
    suite = ET.parse(scratch / 'cocotb.xml').getroot().find('testsuite')
    assert suite is not None
    report['xml_summary'] = {k: suite.get(k) for k in ('tests', 'failures', 'errors', 'skipped')}
    assert report['xml_summary'] == {'tests': '1', 'failures': '0', 'errors': '0', 'skipped': '0'}
    assert all(f'CHECK {tag} time={t}' in proc.stdout for tag, t in [('reset', 5000), ('free', 15000)])
    report['log_sha256'] = file_hash(scratch / 'run.log')
    report['xml_sha256'] = file_hash(scratch / 'cocotb.xml')
    trace = scratch / 'trace.fst'
    assert trace.is_file() and 0 < trace.stat().st_size <= 8_000_000
    report['trace'] = {'path': str(trace), 'bytes': trace.stat().st_size,
                       'sha256': file_hash(trace), 'peak_bytes': trace.stat().st_size}
    vcd = scratch / 'trace.vcd'
    start = time.monotonic()
    with vcd.open('wb') as out:
        converted = subprocess.run(['/usr/bin/fst2vcd', str(trace)], stdout=out,
            stderr=subprocess.PIPE, timeout=5,
            preexec_fn=lambda: resource.setrlimit(resource.RLIMIT_FSIZE, (8_000_000, 8_000_000)))
    report['conversion'] = {'argv': ['/usr/bin/fst2vcd', str(trace)],
        'seconds': time.monotonic() - start, 'returncode': converted.returncode,
        'stderr': converted.stderr.decode(errors='replace'), 'bytes': vcd.stat().st_size,
        'sha256': file_hash(vcd)}
    assert converted.returncode == 0 and 0 < vcd.stat().st_size <= 8_000_000
    report['vcd'], report['fields'] = assess_vcd(vcd.read_bytes())
    save()
