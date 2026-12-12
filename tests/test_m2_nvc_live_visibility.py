"""One opt-in native NVC live internal visibility checkpoint."""
import hashlib
import json
import os
from pathlib import Path
import resource
import subprocess
import time
import xml.etree.ElementTree as ET

import pytest

from test_m2_cross_format_parity import _fixture, _hash, _launcher, VHDL_CORE, VHDL_WRAPPER, create_neutral_cocotb_makefile, load_inspector_inputs
from test_m2_nvc_fst_feasibility import PINS, parse_vcd, selected_value

CASE = '''\
import json
import cocotb
from cocotb.triggers import Timer, ReadOnly
from cocotb.utils import get_sim_time
from src.observation_contract import Request, Binding
from src.live_observation_reader import LiveRead, _sample

DIGEST = "34d8add309e08dfc0f3010bd507ffd3d2a0426f8bc4d9390d676efb83522d6e0"
ORACLE = {5000: {'internal_word': '00000000', 'words[0]': '00000000', 'words[1]': '01010101', 'sentinel': 'UUUUUUUU'},
          15000: {'internal_word': '10100011', 'words[0]': '10100011', 'words[1]': '01011100', 'sentinel': 'UUUUUUUU'}}

def get(parent, name):
    try: return getattr(parent, name), None
    except (AttributeError, KeyError, IndexError) as exc: return None, {'status': 'missing/unexposed', 'error': repr(exc)}
    except Exception as exc: return None, {'status': 'read error', 'error': repr(exc)}

def sample(core, field):
    if core is None: return {'status': 'missing/unexposed', 'error': 'u_core unavailable'}
    array = None
    if field.startswith('words['):
        array, err = get(core, 'words')
        if err: return err
        try: bounds = list(array.range)
        except Exception as exc: return {'status': 'ambiguous index/width', 'path': getattr(array, '_path', None), 'error': 'range: ' + repr(exc)}
        idx = int(field[6])
        try: handle = array[idx]
        except (AttributeError, KeyError, IndexError) as exc: return {'status': 'missing/unexposed', 'path': getattr(array, '_path', None), 'array_indices': bounds, 'error': repr(exc)}
        except Exception as exc: return {'status': 'read error', 'path': getattr(array, '_path', None), 'array_indices': bounds, 'error': repr(exc)}
    else:
        handle, err = get(core, field)
        if err: return err
        bounds = None
    path = getattr(handle, '_path', None)
    try: width = len(handle)
    except Exception as exc: return {'status': 'ambiguous index/width', 'path': path, 'array_indices': bounds, 'error': 'width: ' + repr(exc)}
    try: bits = str(handle.value).upper()
    except Exception as exc: return {'status': 'read error', 'path': path, 'width': width, 'array_indices': bounds, 'error': repr(exc)}
    item = {'path': path, 'width': width, 'array_indices': bounds, 'bits': bits,
            'value_type': type(handle.value).__name__}
    expected_path = core._path + '.' + field
    if path != expected_path or width != 8 or len(bits) != 8 or (bounds is not None and bounds != [0, 1]):
        item['status'] = 'ambiguous index/width'
    else: item['status'] = 'visible with exact bits'
    return item

async def checkpoint(dut, tick, rst, data):
    await ReadOnly()
    now = int(get_sim_time(unit='ps'))
    assert now == tick
    ports = {name: str(getattr(dut, name).value).upper() for name in ('sys_clk', 'sys_rst', 'data_in', 'data_out')}
    assert ports == {'sys_clk': '1', 'sys_rst': str(rst), 'data_in': f'{data:08b}', 'data_out': f'{data:08b}'}
    core, core_error = get(dut, 'u_core')
    fields = {name: sample(core, name) for name in ORACLE[tick]}
    adapter = {}
    for name, item in fields.items():
        if item['status'] == 'visible with exact bits':
            assert item['bits'] == ORACLE[tick][name], (name, item)
            index = int(name[6]) if name.startswith('words[') else None
            logical = 'u_core.' + name
            request = Request(logical, DIGEST, tick, 'ReadOnly', index, 8)
            binding = Binding(logical, DIGEST, index, 8, item['path'], '', (), True)
            result = _sample(dut, LiveRead(request, binding, (0, 1) if index is not None else None), tick)
            adapter[name] = {'reason': result.reason, 'candidate_bits': result.candidate.bits if result.candidate else None,
                             'candidate_path': result.candidate.observed_path if result.candidate else None}
        else: adapter[name] = {'reason': 'no exact source/path/index/width binding'}
    row = {'phase': 'ReadOnly', 'time_ps': now, 'top_ports': ports,
           'core_path': getattr(core, '_path', None), 'core_error': core_error,
           'core_children': [getattr(x, '_path', None) for x in core] if core is not None else [],
           'fields': fields, 'adapter': adapter}
    dut._log.info('M2_NVC_LIVE_JSON=' + json.dumps(row, sort_keys=True))

@cocotb.test()
async def observe(dut):
    dut.sys_clk.value = 0; dut.sys_rst.value = 1; dut.data_in.value = 0
    await Timer(5, unit='ns'); dut.sys_clk.value = 1
    await checkpoint(dut, 5000, 1, 0)
    await Timer(5, unit='ns'); dut.sys_clk.value = 0; dut.sys_rst.value = 0; dut.data_in.value = 0xA3
    await Timer(5, unit='ns'); dut.sys_clk.value = 1
    await checkpoint(dut, 15000, 0, 0xA3)
'''


def test_pure_negative_controls():
    from src.observation_contract import Request, Binding, Candidate, select_observation
    digest = PINS['source']
    request = Request('u_core.words[0]', digest, 5000, 'ReadOnly', 0, 8)
    binding = Binding(request.logical_path, digest, 0, 8, 'processorci_top.u_core.words[0]', 'processorci_top.u_core.words[0][7:0]', (), True)
    candidate = Candidate('live', digest, binding.live_path, 5000, 'ReadOnly', 0, 8, '00000000', phase_verified=True)
    assert select_observation(request, binding, (candidate,)).selected_source == 'live'
    for changed, reason in [(Candidate('live', digest, 'missing', 5000, 'ReadOnly', 0, 8, '00000000', phase_verified=True), 'path_mismatch'),
                            (Candidate('live', digest, binding.live_path, 5000, 'ReadOnly', 1, 8, '00000000', phase_verified=True), 'index_mismatch'),
                            (Candidate('live', digest, binding.live_path, 5000, 'ReadOnly', 0, 7, '0000000', phase_verified=True), 'width_mismatch'),
                            (Candidate('live', digest, binding.live_path, 5000, 'ReadOnly', 0, 8, '00000000', phase_verified=False), 'phase_unverified')]:
        result = select_observation(request, binding, (changed,))
        assert result.selected_source == 'unresolved'
        assert result.rejected[0].reason == reason


def test_live_adapter_negative_controls():
    from src.live_observation_reader import LiveRead, _sample
    from src.observation_contract import Request, Binding

    class Handle:
        def __init__(self, path, value='00000000'):
            self._path, self.value = path, value
        def __len__(self):
            return len(self.value)

    class Root:
        _path = 'processorci_top'
        def __init__(self):
            self.u_core = Handle('processorci_top.u_core')
            self.u_core.internal_word = Handle('processorci_top.u_core.internal_word')

    digest = PINS['source']
    request = Request('u_core.internal_word', digest, 5000, 'ReadOnly', None, 8)
    binding = Binding(request.logical_path, digest, None, 8, 'processorci_top.u_core.internal_word', '', (), True)
    dut = Root()
    assert _sample(dut, LiveRead(request, binding), 5000).candidate.bits == '00000000'
    assert _sample(dut, LiveRead(request, Binding(**{**binding.__dict__, 'live_path': 'processorci_top.u_core.absent'})), 5000).reason == 'missing_handle'
    dut.u_core.internal_word.value = '0000000'
    assert _sample(dut, LiveRead(request, binding), 5000).reason == 'width_mismatch'
    indexed = Request(request.logical_path, digest, 5000, 'ReadOnly', 0, 8)
    assert _sample(dut, LiveRead(indexed, binding), 5000).reason == 'index_mismatch'


@pytest.mark.skipif(os.environ.get('M2_NVC_LIVE') != '1', reason='one opt-in native NVC run')
def test_m2_nvc_live_visibility(tmp_path):
    envdir = Path('/tmp/hdl4b-cocotb-2.1')
    versions = {'nvc': subprocess.check_output(['/usr/bin/nvc', '--version'], text=True).splitlines()[0],
                'cocotb_config': subprocess.check_output([str(envdir / 'bin/cocotb-config'), '--version'], text=True).strip(),
                'cocotb_python': subprocess.check_output([str(envdir / 'bin/python'), '-c', 'import cocotb; print(cocotb.__version__)'], text=True).strip()}
    assert versions == {'nvc': 'nvc 1.23.1 (Using LLVM 23.1.5)', 'cocotb_config': '2.1.0', 'cocotb_python': '2.1.0'}, 'dependency changed: tool version'
    assert _hash('/usr/bin/nvc') == PINS['nvc'], 'dependency changed: NVC bytes'
    assert _hash('/usr/bin/fst2vcd') == PINS['fst2vcd'], 'dependency changed: converter bytes'
    assert hashlib.sha256(VHDL_CORE.encode()).hexdigest() == PINS['source'], 'dependency changed: core source'
    assert hashlib.sha256(VHDL_WRAPPER.encode()).hexdigest() == PINS['wrapper'], 'dependency changed: wrapper source'
    root = tmp_path / 'fixture'
    wrappers, hashes = _fixture(root, 'nvc')
    assert all(hashes[k] == PINS[v] for k, v in [('source', 'source'), ('wrapper', 'wrapper'), ('config', 'config')]), 'dependency changed: fixture bytes'
    case = root / 'm2_parity.py'; case.write_text(CASE)
    hashes['case'] = _hash(case)
    hashes.pop('cocotb')
    scratch = root / 'scratch'; scratch.mkdir()
    argv_log = scratch / 'argv.jsonl'
    inputs = load_inspector_inputs(root / 'parity.json', source_root=root, source_revision='abc123', frontend='nvc', frontend_version='1.23.1', defaults={'timeout_seconds': 30})
    makefile = create_neutral_cocotb_makefile(inputs, str(wrappers), str(root / 'out'), str(root), False,
        frontend_path=_launcher('/usr/bin/nvc', argv_log, scratch), cocotb_name='m2_parity', makefile_path=scratch / 'Makefile')
    command = ['make', '-j1', '-f', str(makefile), 'regression', 'SIM_ARGS=--format=fst --wave=trace.fst --dump-arrays=2',
               'COCOTB_HDL_TIMEUNIT=1ns', 'COCOTB_HDL_TIMEPRECISION=1ps', f'COCOTB_RESULTS_FILE={scratch / "cocotb.xml"}']
    started = time.monotonic()
    proc = subprocess.run(command, cwd=scratch, env={**os.environ, 'PATH': str(envdir / 'bin') + os.pathsep + os.environ['PATH'],
        'PYTHONPATH': str(root) + os.pathsep + str(Path(__file__).resolve().parents[1])}, capture_output=True, text=True, timeout=90)
    duration = time.monotonic() - started
    log = scratch / 'run.log'; log.write_text(proc.stdout + proc.stderr)
    argv = [json.loads(line) for line in argv_log.read_text().splitlines()]
    trace = scratch / 'trace.fst'
    xml = scratch / 'cocotb.xml'
    report = {'command': command, 'duration_seconds': duration, 'returncode': proc.returncode,
              'tool_versions': versions, 'tool_sha256': {'nvc': _hash('/usr/bin/nvc'), 'fst2vcd': _hash('/usr/bin/fst2vcd')},
              'frontend_argv': argv, 'hashes': hashes, 'makefile_sha256': _hash(makefile),
              'log_sha256': _hash(log), 'xml_sha256': _hash(xml) if xml.exists() else None,
              'trace': {'bytes': trace.stat().st_size, 'sha256': _hash(trace)} if trace.exists() else None}
    report_path = tmp_path / 'checkpoint.json'
    def save(): report_path.write_text(json.dumps(report, indent=2) + '\n'); print('M2_NVC_LIVE_REPORT=' + str(report_path))
    assert [a[a.index('-a') + 1] for a in argv if '-a' in a] == [str(root / 'parity_core.vhd'), str(wrappers / 'parity_wrapper.vhdl')]
    runs = [a for a in argv if '-r' in a]
    assert len(runs) == 1 and '-e' in runs[0] and '--load' in runs[0]
    assert runs[0].index('-e') < runs[0].index('-r') < runs[0].index('--load')
    assert all(runs[0].count(flag) == 1 and runs[0].index(flag) > runs[0].index('-r') for flag in ('--format=fst', '--wave=trace.fst', '--dump-arrays=2'))
    report['xml'] = {k: ET.parse(xml).getroot().find('testsuite').get(k) for k in ('tests', 'failures', 'errors', 'skipped')} if xml.exists() else None
    report['live'] = [json.loads(line.split('M2_NVC_LIVE_JSON=', 1)[1]) for line in log.read_text().splitlines() if 'M2_NVC_LIVE_JSON=' in line]
    if proc.returncode or len(report['live']) != 2 or not trace.exists():
        save(); pytest.fail(f'NVC live case failed or incomplete: {report_path}')
    assert report['xml'] == {'tests': '1', 'failures': '0', 'errors': '0', 'skipped': '0'}
    assert 0 < trace.stat().st_size <= 8_000_000
    vcd = scratch / 'trace.vcd'
    with vcd.open('wb') as out:
        converted = subprocess.run(['/usr/bin/fst2vcd', str(trace)], stdout=out, stderr=subprocess.PIPE, timeout=5,
            preexec_fn=lambda: resource.setrlimit(resource.RLIMIT_FSIZE, (8_000_000, 8_000_000)))
    report['conversion'] = {'returncode': converted.returncode, 'bytes': vcd.stat().st_size, 'sha256': _hash(vcd),
                            'stderr': converted.stderr.decode(errors='replace')}
    assert converted.returncode == 0 and 0 < vcd.stat().st_size <= 8_000_000
    declarations, events, scale_fs, scales = parse_vcd(vcd.read_bytes())
    report['vcd'] = {'timescales': scales, 'declarations': declarations, 'event_count': len(events)}
    comparisons = {}
    for row in report['live']:
        tick = row['time_ps']; comparisons[str(tick)] = {}
        for field, sample in row['fields'].items():
            path = 'processorci_top.u_core.' + field + '[7:0]'
            wave = selected_value(declarations, events, path, tick, 8, scale_fs)
            identity = sample.get('status') == 'visible with exact bits' and sample.get('path') == 'processorci_top.u_core.' + field and sample.get('width') == 8 and (not field.startswith('words[') or sample.get('array_indices') == [0, 1]) and wave.get('status') == 'resolved'
            comparisons[str(tick)][field] = {'identity_verified': identity, 'wave': wave, 'live_bits': sample.get('bits'),
                                              'settled_agreement': wave.get('bits') == sample.get('bits') if identity else None}
    report['comparisons'] = comparisons
    save()
    assert [r['time_ps'] for r in report['live']] == [5000, 15000]
    assert all(c['settled_agreement'] is not False for row in comparisons.values() for c in row.values())
