"""Bounded, opt-in, same-fixture Verilator FST/VCD cost and visibility checkpoint."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET

import pytest

from test_m2_cross_format_parity import (
    EXPECTED, _fixture, _hash, _launcher, create_neutral_cocotb_makefile,
    load_inspector_inputs,
)
from test_m2_verilator_live_visibility import LIVE_TEST, FIELDS, _strict_vcd

PINS = {
    'verilator': 'd74a5f9cbe9665135fcdcfe2415894e26951d98eb5f01621c38955e6845003d9',
    'time': 'ccc576561484fe2c3f83bbceabfeba78408e59ac9c9a8161ad2a017b1037663d',
    'fst2vcd': '727e1d46c9e0163a2e9fe393dfaab5b73f13915d98d433ffbfc3456ba678c622',
    'source': 'c5ae5537ca8eebc339b1058ccc6719a87efe3c02a5c64b3d386e3b2fbd510baf',
    'wrapper': '942c262e5d7090213f904edc7d6336669886969f3c1b62fb8cd7490a76cdc827',
    'case': '9f404061b4126b0310dea4c00cf29ef7d19ec868d9d74a43c8fa6dada371a841',
}
VISIBILITY = {'--vpi', '--public-flat-rw', '--trace', '--trace-structs', '--trace-underscore'}


def _sha_bytes(data):
    return hashlib.sha256(data).hexdigest()


def _preflight():
    for name in ('verilator', 'time', 'fst2vcd'):
        assert _hash('/usr/bin/' + name) == PINS[name], name
    envdir = Path('/tmp/hdl4b-cocotb-2.1')
    python, config = envdir / 'bin/python', envdir / 'bin/cocotb-config'
    assert python.is_file() and config.is_file()
    assert subprocess.check_output([str(config), '--version'], text=True).strip() == '2.1.0'
    assert subprocess.check_output([str(python), '-c', 'import cocotb; print(cocotb.__version__)'], text=True).strip() == '2.1.0'
    assert subprocess.check_output(['/usr/bin/verilator', '--version'], text=True).startswith('Verilator 5.054 ')
    assert subprocess.check_output(['/usr/bin/time', '--version'], text=True).startswith('time (GNU Time) 1.10')
    assert _sha_bytes(LIVE_TEST.encode()) == PINS['case']
    return envdir


def _validate_config(config, mode):
    flags = config.get('tool_options', {}).get('simulation', {}).get('flags', {}).get('verilator', [])
    assert flags == (['--trace-fst'] if mode == 'fst' else []), (mode, flags)


def _validate_compile(argv, mode):
    compiles = [a for a in argv if '-cc' in a]
    assert len(compiles) == 1, compiles
    args = compiles[0]
    assert VISIBILITY.issubset(args), args
    assert args.count('--trace-fst') == (1 if mode == 'fst' else 0), args
    return args


def _metric(path):
    raw = Path(path).read_text().strip()
    parts = raw.split()
    assert len(parts) == 2, raw
    assert re.fullmatch(r'\d+(?:\.\d+)?', parts[0]) and re.fullmatch(r'\d+', parts[1]), raw
    seconds, rss = float(parts[0]), int(parts[1])
    assert seconds >= 0 and rss > 0, raw
    return {'elapsed_seconds': seconds, 'max_process_rss_kib': rss, 'raw': raw}


def _xml(path):
    root = ET.parse(path).getroot()
    cases = list(root.iter('testcase'))
    failures = list(root.iter('failure'))
    errors = list(root.iter('error'))
    assert len(cases) == 1 and not failures and not errors, (cases, failures, errors)
    return {'testcases': len(cases), 'failures': len(failures), 'errors': len(errors)}


def _trace(path, mode):
    path = Path(path)
    assert path.is_file() and path.stat().st_size > 0, path
    data = path.read_bytes()
    if mode == 'fst':
        assert len(data) >= 9 and data[0] == 0 and int.from_bytes(data[1:9], 'big') > 0, data[:16]
    else:
        assert data.startswith(b'$version ') and b'$timescale' in data and b'$enddefinitions' in data, data[:200]
    return {'bytes': len(data), 'sha256': _sha_bytes(data)}


def _live(log):
    rows = [json.loads(line.split('M2_VERILATOR_LIVE_JSON=', 1)[1])
            for line in log.splitlines() if 'M2_VERILATOR_LIVE_JSON=' in line]
    assert [row['time_ps'] for row in rows] == [5000, 15000], rows
    for row in rows:
        t = row['time_ps']
        assert row['phase'] == 'ReadOnly' and row['core_path'] == 'processorci_top.u_core'
        assert row['top_ports'] == {field: EXPECTED[t][field] for field in ('sys_clk', 'sys_rst', 'data_in', 'data_out')}
        assert set(row['fields']) == set(FIELDS)
        for field, item in row['fields'].items():
            assert item['status'] == 'visible with exact bits', item
            assert item['path'] == 'processorci_top.u_core.' + field, item
            assert item['declared_width'] == item['bit_count'] == 8, item
            assert item['bits'] == EXPECTED[t][field], item
            assert item['index'] == (int(field[6]) if field.startswith('words[') else None), item
            assert item['indices'] == ([0, 1] if field.startswith('words[') else None), item
    return rows


def _wave(vcd, direct_vcd=False):
    # The source-bound reader checks path, range, width and distinct selected IDs.
    # Verilator's direct VCD flattens words[0:1] into u_core; fst2vcd inserts
    # an sv_array words scope. Normalize only those two exact source names for
    # the existing source-bound reader, leaving IDs and value events untouched.
    reader_vcd = vcd
    if direct_vcd:
        for field in ('words[0]', 'words[1]'):
            declaration = re.findall(r'^\s*\$var\s+wire\s+8\s+\S+\s+'
                                     + re.escape(field) + r'\s+\[7:0\]\s+\$end\s*$',
                                     vcd, re.MULTILINE)
            assert len(declaration) == 1, (field, declaration)
            reader_vcd = reader_vcd.replace(declaration[0],
                '$scope sv_array words $end\n' + declaration[0] + '\n$upscope $end', 1)
    parsed = _strict_vcd(reader_vcd)
    # Reject conflicting values at the exact selected event, where last-event wins
    # would otherwise hide ambiguity.
    events = {}
    tick = 0
    for raw in vcd.splitlines():
        line = raw.strip()
        if line.startswith('#'):
            tick = int(line[1:])
        elif re.fullmatch(r'b[01xXzZ]+\s+\S+', line):
            bits, ident = line[1:].split()
            events.setdefault((tick, ident), []).append(bits.upper().zfill(8))
        elif re.fullmatch(r'[01xXzZ]\S+', line):
            events.setdefault((tick, line[1:]), []).append(line[0].upper().zfill(8))
    for field, item in parsed['fields'].items():
        for t in EXPECTED:
            assert len(events.get((t, item['id']), [])) <= 1, (field, t)
            assert item['values'][t] == {'bits': EXPECTED[t][field], 'known_mask': '11111111'}, (field, t, item)
    return parsed


def _run_timed(command, cwd, env, metric_file, log_file):
    argv = ['/usr/bin/time', '-f', '%e %M', '-o', str(metric_file), *command]
    result = subprocess.run(argv, cwd=cwd, env=env, text=True, capture_output=True, timeout=90)
    log_file.write_text(result.stdout + result.stderr)
    assert result.returncode == 0, (argv, result.returncode, log_file)
    return {'argv': argv, 'returncode': result.returncode, **_metric(metric_file), 'log_sha256': _hash(log_file)}


def _mode(root, mode, envdir):
    wrappers, hashes = _fixture(root, 'verilator')
    (root / 'm2_parity.py').write_text(LIVE_TEST)
    hashes['case'] = _hash(root / 'm2_parity.py')
    assert {k: hashes[k] for k in ('source', 'wrapper', 'case')} == {k: PINS[k] for k in ('source', 'wrapper', 'case')}
    config_path = root / 'parity.json'
    config = json.loads(config_path.read_text())
    if mode == 'vcd':
        config.pop('tool_options')
        config_path.write_text(json.dumps(config, sort_keys=True) + '\n')
    _validate_config(config, mode)
    scratch = root / 'scratch'
    scratch.mkdir()
    argv_log = scratch / 'argv.jsonl'
    inputs = load_inspector_inputs(config_path, source_root=root, source_revision='abc123',
                                   frontend='verilator', frontend_version='5.054',
                                   defaults={'timeout_seconds': 30})
    makefile = create_neutral_cocotb_makefile(
        inputs, str(wrappers), str(root / 'out'), str(root), False,
        frontend_path=_launcher('/usr/bin/verilator', argv_log, scratch),
        cocotb_name='m2_parity', makefile_path=scratch / 'Makefile')
    hashes.update({'config': _hash(config_path), 'makefile': _hash(makefile)})
    env = {**os.environ, 'PATH': str(envdir / 'bin') + os.pathsep + os.environ['PATH'],
           'PYTHONPATH': str(root), 'COCOTB_HDL_TIMEUNIT': '1ns',
           'COCOTB_HDL_TIMEPRECISION': '1ps'}
    common = ['make', '-j1', '-f', str(makefile)]
    build = _run_timed([*common, 'sim_build/Vtop'], scratch, env,
                       scratch / 'build.time', scratch / 'build.log')
    argv_build = [json.loads(line) for line in argv_log.read_text().splitlines()]
    compile_args = _validate_compile(argv_build, mode)
    build_count = len([a for a in argv_build if '-cc' in a])
    xml_path = scratch / (mode + '.xml')
    run = _run_timed([*common, 'regression', 'SIM_ARGS=--trace',
                      'COCOTB_HDL_TIMEUNIT=1ns', 'COCOTB_HDL_TIMEPRECISION=1ps',
                      f'COCOTB_RESULTS_FILE={xml_path}'], scratch, env,
                     scratch / 'run.time', scratch / 'run.log')
    argv_all = [json.loads(line) for line in argv_log.read_text().splitlines()]
    assert len([a for a in argv_all if '-cc' in a]) == build_count == 1, 'regression recompiled'
    assert _hash(makefile) == hashes['makefile']
    assert _hash(config_path) == hashes['config']
    assert all(_hash(path) == PINS[key] for path, key in
               ((root / 'parity_core.sv', 'source'), (wrappers / 'parity_wrapper.sv', 'wrapper'),
                (root / 'm2_parity.py', 'case')))
    log = (scratch / 'run.log').read_text()
    assert 'Initialized cocotb v2.1.0' in log
    live = _live(log)
    xml = _xml(xml_path)
    trace_path = scratch / ('dump.fst' if mode == 'fst' else 'dump.vcd')
    assert not (scratch / ('dump.vcd' if mode == 'fst' else 'dump.fst')).exists()
    trace = _trace(trace_path, mode)
    return {'mode': mode, 'root': str(root), 'hashes': hashes, 'compile_argv': compile_args,
            'compile_argv_sha256': _sha_bytes(json.dumps(compile_args, separators=(',', ':')).encode()),
            'frontend_argv': argv_all, 'build': build, 'run': run,
            'xml': {**xml, 'sha256': _hash(xml_path)}, 'live': live,
            'trace': trace, 'trace_path': str(trace_path)}


@pytest.mark.skipif(os.environ.get('M2_VERILATOR_FORMAT_COST') != '1', reason='bounded opt-in cost checkpoint')
def test_m2_verilator_format_cost(tmp_path):
    envdir = _preflight()  # Stop before either build on any dependency mismatch.
    fst = _mode(tmp_path / 'fst', 'fst', envdir)
    vcd = _mode(tmp_path / 'vcd', 'vcd', envdir)
    a = json.loads((Path(fst['root']) / 'parity.json').read_text())
    b = json.loads((Path(vcd['root']) / 'parity.json').read_text())
    a.pop('tool_options')
    assert a == b
    for key in ('source', 'wrapper', 'case'):
        assert fst['hashes'][key] == vcd['hashes'][key]
    assert fst['compile_argv'].count('--trace-fst') == 1 and '--trace-fst' not in vcd['compile_argv']
    # Paths differ by scratch root; all other frontend arguments must match.
    normalized = []
    for item in (fst, vcd):
        args = [arg.replace(item['root'], '<ROOT>') for arg in item['compile_argv'] if arg != '--trace-fst']
        normalized.append(args)
    assert normalized[0] == normalized[1]
    assert _hash(fst['trace_path']) == fst['trace']['sha256']
    converted = subprocess.run(['/usr/bin/fst2vcd', fst['trace_path']],
                               capture_output=True, timeout=20)
    assert converted.returncode == 0 and converted.stdout
    converted_path = Path(fst['root']) / 'scratch' / 'converted.vcd'
    converted_path.write_bytes(converted.stdout)
    fst_wave = _wave(converted.stdout.decode())
    vcd_wave = _wave(Path(vcd['trace_path']).read_text(), direct_vcd=True)
    comparisons = []
    for t in EXPECTED:
        for field in FIELDS:
            left = fst_wave['fields'][field]
            right = vcd_wave['fields'][field]
            assert left['path'] == right['path'] == FIELDS[field]
            assert left['width'] == right['width'] == 8
            assert left['range'] == right['range'] == '[7:0]'
            assert left['values'][t] == right['values'][t]
            comparisons.append({'time_ps': t, 'field': field, 'fst_id': left['id'],
                                'vcd_id': right['id'], 'bits': left['values'][t]['bits'],
                                'known_mask': left['values'][t]['known_mask']})
    report = {'pins': PINS, 'tools': {'verilator_version': subprocess.check_output(['/usr/bin/verilator', '--version'], text=True).strip(),
              'gnu_time_version': '1.10', 'cocotb_version': '2.1.0'},
              'fst': fst, 'vcd': vcd, 'converted_vcd': {'sha256': _hash(converted_path),
              'bytes': converted_path.stat().st_size, 'argv': ['/usr/bin/fst2vcd', fst['trace_path']]},
              'comparisons': comparisons, 'phase_equivalence': 'unresolved'}
    report_path = tmp_path / 'checkpoint.json'
    report_path.write_text(json.dumps(report, indent=2) + '\n')
    print('M2_FORMAT_COST_REPORT=' + str(report_path))


@pytest.mark.parametrize('case', ['missing_flag', 'duplicate_flag', 'changed_source', 'changed_case',
    'missing_trace', 'missing_xml', 'xml_failure', 'missing_metric', 'malformed_metric',
    'wrong_path', 'wrong_index', 'wrong_width', 'wrong_time', 'ambiguous_event', 'changed_trace_pin'])
def test_pure_fail_closed_controls(tmp_path, case):
    def rejected(fn):
        with pytest.raises((AssertionError, FileNotFoundError, ET.ParseError)):
            fn()
    if case in ('missing_flag', 'duplicate_flag'):
        args = ['-cc', *VISIBILITY] + (['--trace-fst'] * (0 if case == 'missing_flag' else 2))
        rejected(lambda: _validate_compile([args], 'fst'))
    elif case in ('changed_source', 'changed_case'):
        key = 'source' if case == 'changed_source' else 'case'
        rejected(lambda: assert_pin(key, b'changed'))
    elif case in ('missing_trace', 'changed_trace_pin'):
        path = tmp_path / 'dump.fst'
        if case == 'changed_trace_pin':
            path.write_bytes(b'\x00changed')
            rejected(lambda: assert_trace_pin(path, '0' * 64))
        else:
            rejected(lambda: _trace(path, 'fst'))
    elif case in ('missing_xml', 'xml_failure'):
        path = tmp_path / 'case.xml'
        if case == 'xml_failure':
            path.write_text('<testsuite><testcase/><failure/></testsuite>')
        rejected(lambda: _xml(path))
    elif case in ('missing_metric', 'malformed_metric'):
        path = tmp_path / 'metric'
        if case == 'malformed_metric':
            path.write_text('bad 100\n')
        rejected(lambda: _metric(path))
    elif case in ('wrong_path', 'wrong_index', 'wrong_width', 'wrong_time'):
        row = {'time_ps': 5000, 'phase': 'ReadOnly', 'core_path': 'processorci_top.u_core',
               'top_ports': {field: EXPECTED[5000][field] for field in ('sys_clk', 'sys_rst', 'data_in', 'data_out')},
               'fields': {field: {'status': 'visible with exact bits', 'path': 'processorci_top.u_core.' + field,
                         'declared_width': 8, 'bit_count': 8, 'bits': EXPECTED[5000][field],
                         'index': int(field[6]) if field.startswith('words[') else None,
                         'indices': [0, 1] if field.startswith('words[') else None} for field in FIELDS}}
        if case == 'wrong_path': row['fields']['internal_word']['path'] = 'wrong'
        if case == 'wrong_index': row['fields']['words[0]']['index'] = 1
        if case == 'wrong_width': row['fields']['words[1]']['declared_width'] = 7
        if case == 'wrong_time': row['time_ps'] = 6000
        other = json.loads(json.dumps(row))
        other['time_ps'] = 15000
        other['top_ports'] = {field: EXPECTED[15000][field] for field in ('sys_clk', 'sys_rst', 'data_in', 'data_out')}
        for field in FIELDS: other['fields'][field]['bits'] = EXPECTED[15000][field]
        log = '\n'.join('M2_VERILATOR_LIVE_JSON=' + json.dumps(r) for r in (row, other))
        rejected(lambda: _live(log))
    elif case == 'ambiguous_event':
        vcd = '$timescale 1ps $end\n$scope module processorci_top $end\n$scope module u_core $end\n'
        vcd += '$var wire 8 ! internal_word [7:0] $end\n$scope sv_array words $end\n'
        vcd += '$var wire 8 " words[0] [7:0] $end\n$var wire 8 # words[1] [7:0] $end\n'
        vcd += '$upscope $end\n$upscope $end\n$upscope $end\n'
        for t in EXPECTED:
            vcd += f'#{t}\n'
            for field, ident in (('internal_word', '!'), ('words[0]', '"'), ('words[1]', '#')):
                vcd += 'b' + EXPECTED[t][field] + ' ' + ident + '\n'
        vcd += '#5000\nb00000000 !\n'
        rejected(lambda: _wave(vcd))


def assert_pin(key, data):
    assert _sha_bytes(data) == PINS[key]


def assert_trace_pin(path, expected):
    assert _hash(path) == expected
