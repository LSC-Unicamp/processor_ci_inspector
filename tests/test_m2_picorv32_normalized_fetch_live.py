"""One opt-in real PicoRV32 normalized fetch-input checkpoint and pure controls."""
import asyncio
from dataclasses import asdict, replace
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from unittest.mock import patch
import xml.etree.ElementTree as ET

import pytest

from src import Datapath, live_observation_reader as reader
from src.live_observation_reader import LiveRead, read_batch
from src.observation_contract import Binding, Candidate, Request, Result, select_observation

HERE = Path(__file__).resolve()
ROOT = HERE.parents[1]
EXCERPT = ROOT / 'tests/fixtures/m2_picorv32_normalized_fetch_live_excerpt.json'
MAKEFILE_TEMPLATE = "# Makefile generated for a resolved neutral Inspector simulation job.\nPROCESSOR_CI_HASH := \\#\noverride SIM := verilator\noverride CMD := __SCRATCH_ROOT__/verilator-capture\noverride TOPLEVEL_LANG := verilog\noverride COCOTB_TOPLEVEL := processorci_top\noverride COCOTB_TEST_MODULES := test_m2_picorv32_normalized_fetch_live\noverride VERILOG_SOURCES := /home/gabcro/Code/Processor_CI/RV-Bench/cores/picorv32/picorv32.v /home/gabcro/Code/Processor_CI/wrappers/internal/ahblite_to_wishbone.sv /home/gabcro/Code/Processor_CI/wrappers/internal/axi4lite_to_wishbone.sv /home/gabcro/Code/Processor_CI/wrappers/internal/axi4_to_wishbone.sv /home/gabcro/Code/Processor_CI/wrappers/picorv32.sv\nCOMPILE_ARGS := +1364-2005ext+.v +1800-2017ext+.sv -Wno-fatal -Wno-lint --trace --trace-structs --trace-underscore -DSIMULATION --language 1800-2017 --trace-fst\nexport OUTPUT_DIR := __SCRATCH_ROOT__/output/picorv32\nexport OLLAMA := False\noverride SIM_BUILD := sim_build\nCOCOTB_PLUSARGS := +MEMORY_HEX=/home/gabcro/Code/Processor_CI/wrappers/internal/memory.hex\nPROCESSOR_CI_VERILATOR_ROOT = $(shell $(CMD) -V | sed -n 's/^[[:space:]]*VERILATOR_ROOT[[:space:]]*=[[:space:]]*//p' | head -1)\nPROCESSOR_CI_COCOTB_VERILATOR_DIR = $(shell cocotb-config --share)/lib/verilator\nBUILD_ARGS += VPATH=$(PROCESSOR_CI_COCOTB_VERILATOR_DIR):$(PROCESSOR_CI_VERILATOR_ROOT)/include:$(PROCESSOR_CI_VERILATOR_ROOT)/include/vltstd\ninclude $(shell cocotb-config --makefiles)/Makefile.sim\n"
LAUNCHER_TEMPLATE = '#!/tmp/hdl4b-cocotb-2.1/bin/python\nimport json,os,sys\nfrom pathlib import Path\nwith Path(\'__SCRATCH_ROOT__/frontend_argv.jsonl\').open("a") as f: f.write(json.dumps(sys.argv[1:])+"\\n")\nos.execv("/usr/bin/verilator",["/usr/bin/verilator",*sys.argv[1:]])\n'
SOURCE = Path('/home/gabcro/Code/Processor_CI/RV-Bench/cores/picorv32/picorv32.v')
CONFIG = Path('/home/gabcro/Code/Processor_CI/RV-Bench/config/cores/picorv32.json')
WRAPPER = Path('/home/gabcro/Code/Processor_CI/wrappers/picorv32.sv')
DIGEST = '0836050971b3c6cdd28ac3b1e5719a67fb645161912bef1e472e63995ceb0622'
LIVE = 'processorci_top.Processor.mem_addr'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def binding():
    return Binding('Processor.mem_addr', DIGEST, None, 32, LIVE, LIVE, ('D',), True)


class Handle:
    def __init__(self, path, bits='0' * 32, width=32, children=None):
        self._path, self.value, self.width, self.children = path, bits, width, children or {}

    def __getattr__(self, name):
        try:
            return self.children[name]
        except KeyError:
            raise AttributeError(name) from None

    def __len__(self):
        return self.width


def pure_item():
    b = binding()
    item = LiveRead(Request(b.logical_path, DIGEST, 34002, 'ReadOnly', None, 32), b)
    leaf = Handle(LIVE)
    core = Handle('processorci_top.Processor', children={'mem_addr': leaf})
    top = Handle('processorci_top', children={'Processor': core})
    return item, top, leaf


@pytest.mark.parametrize('change,reason', [
    ('digest', 'source_mismatch'), ('path', 'path_mismatch'),
    ('width', 'width_mismatch'), ('time', 'time_mismatch'),
    ('missing', 'missing_handle'), ('trigger', 'phase_unverified')])
def test_pure_fail_closed(change, reason):
    item, dut, leaf = pure_item()
    if change == 'digest':
        item = replace(item, request=replace(item.request, source_digest='a' * 64))
    elif change == 'path':
        leaf._path = LIVE + '_decoy'
    elif change == 'width':
        leaf.width = 31
    elif change == 'time':
        item = replace(item, request=replace(item.request, time_ps=34001))
    elif change == 'missing':
        del dut.children['Processor'].children['mem_addr']

    async def trigger():
        if change == 'trigger':
            raise RuntimeError('trigger failed')

    with patch.object(reader, '_await_readonly', trigger), patch.object(reader, '_time_ps', lambda: 34002):
        result, = asyncio.run(read_batch(dut, (item,)))
    assert result.candidate is None and result.reason == reason



@pytest.mark.parametrize('change', ['source', 'path', 'phase', 'mask'])
def test_pure_consumer_rejects_stale_input(change):
    b = binding()
    result = Result(b.logical_path, DIGEST, 34002, 'ReadOnly', None, 32,
                    'live', 'visible', LIVE, '0' * 32, '1' * 32, ())
    if change == 'source':
        result = replace(result, source_digest='a' * 64)
    elif change == 'path':
        result = replace(result, observed_path=LIVE + '_stale')
    elif change == 'phase':
        result = replace(result, phase='settled-at-timestamp')
    else:
        result = replace(result, known_mask='0' + '1' * 31)
    assert Datapath._normalized_fetch_address(result, b) is None


def test_waveform_settled_cannot_satisfy_readonly():
    b = binding()
    req = Request(b.logical_path, DIGEST, 34002, 'ReadOnly', None, 32)
    wave = Candidate('waveform', DIGEST, LIVE, 34002, 'settled-at-timestamp', None, 32,
                     '0' * 32, phase_verified=True, element_ids=('D',),
                     time_unit_ps_proofs=(1,), time_ticks=34002)
    result = select_observation(req, b, (wave,))
    assert result.selected_source == 'unresolved'
    assert result.rejected[0].reason == 'phase_mismatch'


try:
    import cocotb
    from cocotb.triggers import Timer
    from cocotb.utils import get_sim_time
except ImportError:
    cocotb = None

if cocotb is not None:
    @cocotb.test()
    async def capture_normalized_fetch(dut):
        log = Path(os.environ['M2_NORMALIZED_FETCH_LOG'])
        def emit(**row):
            with log.open('a') as stream:
                stream.write(json.dumps(row, sort_keys=True) + '\n')
        def now():
            return int(get_sim_time(unit='ps'))
        dut.sys_clk.value = 0
        dut.rst_n.value = 0
        dut.core_ack.value = 0
        dut.core_data_in.value = 0
        for number in range(2):
            await Timer(5000, unit='ps')
            dut.sys_clk.value = 1
            await Timer(1000, unit='ps')
            emit(kind='reset_edge', number=number, time_ps=now()-1000,
                 sys_clk=1, rst_n=int(dut.rst_n.value))
            assert int(dut.rst_n.value) == 0
            dut.sys_clk.value = 0
            await Timer(4000, unit='ps')
        dut.rst_n.value = 1
        emit(kind='reset_release', time_ps=now(), rst_n=1)
        instances = [h for h in dut if h._name == 'Processor']
        assert len(instances) == 1
        processor = instances[0]
        internal = processor._get('mem_addr')
        instr = processor._get('mem_instr')
        top = dut._get('core_addr')
        assert internal is not None and instr is not None and top is not None
        assert processor._path == 'processorci_top.Processor' and internal._path == LIVE
        assert instr._path == 'processorci_top.Processor.mem_instr'
        assert top._path == 'processorci_top.core_addr'
        assert len(internal) == len(top) == 32
        assert (internal.range.left, internal.range.right) == (31, 0)
        assert (top.range.left, top.range.right) == (31, 0)
        b = binding()
        seen = set()
        for cycle in range(100):
            dut.core_ack.value = 0
            await Timer(1000, unit='ps')
            request_time = now()
            pre = {'valid': int(dut.core_stb.value), 'write': int(dut.core_we.value),
                   'select': int(dut.core_sel.value), 'address': int(top.value),
                   'mem_instr': int(instr.value)}
            emit(kind='request', cycle=cycle, time_ps=request_time, **pre)
            response = {0: 0x13, 4: 0x13, 8: 0x6f}.get(pre['address'], 0)
            if pre['valid'] and not pre['write']:
                dut.core_data_in.value = response
                dut.core_ack.value = 1
            await Timer(1, unit='ps')
            response_time = now()
            emit(kind='response', cycle=cycle, time_ps=response_time,
                 ack=int(dut.core_ack.value), data=response)
            await Timer(999, unit='ps')
            # This is the only ReadOnly trigger for a qualified checkpoint.
            # Public read_batch owns it; the case never awaits ReadOnly itself.
            if (pre['valid'] and pre['mem_instr'] and not pre['write'] and
                    not pre['select'] and pre['address'] in (0, 4) and
                    pre['address'] not in seen):
                sample_time = now()
                req = Request(b.logical_path, DIGEST, sample_time, 'ReadOnly', None, 32)
                result, = await read_batch(dut, (LiveRead(req, b),))
                candidate = result.candidate
                chosen = select_observation(req, b, (candidate,)) if candidate else None
                valid, ack = int(dut.core_stb.value), int(dut.core_ack.value)
                write, select = int(dut.core_we.value), int(dut.core_sel.value)
                address, instruction = int(top.value), int(instr.value)
                top_bits = str(top.value).upper()
                row = {'kind': 'live', 'cycle': cycle, 'time_ps': now(),
                       'request': asdict(req), 'candidate': asdict(candidate) if candidate else None,
                       'reason': result.reason, 'selection': asdict(chosen) if chosen else None,
                       'instance_count': len(instances), 'instance_path': processor._path,
                       'range': '[31:0]', 'core_addr_path': top._path,
                       'core_addr_width': len(top), 'core_addr_range': '[31:0]',
                       'core_addr_bits': top_bits,
                       'core_addr_known_mask': ''.join('1' if x in '01' else '0' for x in top_bits),
                       'mem_instr_path': instr._path, 'mem_instr': instruction,
                       'valid': valid, 'ack': ack, 'write': write, 'select': select,
                       'address': address}
                emit(**row)
                assert result.reason is None and candidate is not None, result
                assert (candidate.source, candidate.source_digest, candidate.observed_path,
                        candidate.time_ps, candidate.phase, candidate.phase_verified,
                        candidate.index, candidate.width, candidate.bits) == (
                            'live', DIGEST, LIVE, sample_time, 'ReadOnly', True,
                            None, 32, f'{address:032b}')
                assert chosen.selected_source == 'live' and chosen.bits == candidate.bits
                assert chosen.known_mask == '1' * 32
                assert (chosen.logical_path, chosen.source_digest, chosen.observed_path,
                        chosen.index, chosen.width, chosen.time_ps, chosen.phase,
                        chosen.bits, chosen.known_mask) == (
                            b.logical_path, DIGEST, LIVE, None, 32, sample_time,
                            'ReadOnly', f'{address:032b}', '1' * 32)
                normalized_address = Datapath._normalized_fetch_address(chosen, b)
                assert normalized_address == address
                class RawAddressTrap:
                    @property
                    def core_addr(self):
                        raise AssertionError('raw address accessed')
                    core_stb = 1
                    core_ack = 1
                    core_we = 0
                events, seen_pcs = [], set()
                Datapath._record_signature_fetch(RawAddressTrap(), cycle, events, seen_pcs,
                                                 normalized_result=chosen, verified_binding=b)
                assert events == [] and seen_pcs == set()
                assert Datapath._normalized_fetch_address(
                    replace(chosen, phase='settled-at-timestamp'), b) is None
                assert Datapath._normalized_fetch_address(
                    replace(chosen, known_mask='0' * 32), b) is None
                emit(kind='consumer', cycle=cycle, time_ps=sample_time,
                     normalized_address=normalized_address, raw_address_accessed=False,
                     signature_events=events, signature_seen_pcs=sorted(seen_pcs),
                     result=asdict(chosen), binding=asdict(b))
                assert valid == ack == instruction == 1 and write == select == 0
                assert address == pre['address'] and now() == sample_time
            else:
                sample_time = now()
                valid, ack = int(dut.core_stb.value), int(dut.core_ack.value)
                write, select = int(dut.core_we.value), int(dut.core_sel.value)
                address, instruction = int(top.value), int(instr.value)
            await Timer(1, unit='ps')
            edge_time = now()
            dut.sys_clk.value = 1
            await Timer(1000, unit='ps')
            if pre['valid'] == valid == ack == instruction == 1 and pre['write'] == write == 0 and pre['select'] == select == 0 and pre['address'] == address:
                emit(kind='accepted_fetch', cycle=cycle, address=address,
                     request_time_ps=request_time, response_time_ps=response_time,
                     sample_time_ps=sample_time, edge_time_ps=edge_time,
                     pre_edge=pre, valid=valid, ack=ack, write=write,
                     select=select, mem_instr=instruction, response_data=response)
                if address in (0, 4):
                    seen.add(address)
            dut.sys_clk.value = 0
            await Timer(3000, unit='ps')
            if seen == {0, 4}:
                break
        assert seen == {0, 4}, f'only {seen} accepted instruction addresses'


def _artifact(path):
    return {'size': path.stat().st_size, 'sha256': sha(path)} if path.exists() else None


@pytest.mark.skipif(os.environ.get('M2_PICO_NORMALIZED_FETCH') != '1', reason='one opt-in real pair run')
def test_real_pair_normalized_fetch():
    pins = {'published_config': (CONFIG, '5d1ebde8a445dccafb619c42a8c10780b9bbcf96d79c13728da13091216d50d1'),
            'core_top': (SOURCE, DIGEST),
            'wrapper': (WRAPPER, 'a65ce8b18ab0bfc84589ae9e6f52f7678566c2d45f6c423ca89ef5dc3f8d8bae'),
            'verilator': (Path('/usr/bin/verilator'), 'd74a5f9cbe9665135fcdcfe2415894e26951d98eb5f01621c38955e6845003d9')}
    assert all(sha(path) == digest for path, digest in pins.values())
    assert subprocess.check_output(['git', '-C', str(SOURCE.parent), 'rev-parse', 'HEAD'], text=True).strip() == '87c89acc18994c8cf9a2311e871818e87d304568'
    envdir = Path('/tmp/hdl4b-cocotb-2.1')
    assert subprocess.check_output(['/usr/bin/verilator', '--version'], text=True).startswith('Verilator 5.054')
    assert subprocess.check_output([str(envdir/'bin/python'), '-c', 'import cocotb;print(cocotb.__version__)'], text=True).strip() == '2.1.0'
    root = Path(tempfile.mkdtemp(prefix='m2-picorv32-normalized-fetch-', dir='/tmp'))
    makefile = root/'Makefile'
    makefile.write_text(MAKEFILE_TEMPLATE.replace('__SCRATCH_ROOT__', str(root)))
    launcher = root/'verilator-capture'
    launcher.write_text(LAUNCHER_TEMPLATE.replace('__SCRATCH_ROOT__', str(root)))
    launcher.chmod(0o755)
    shutil.copy2(CONFIG, root/'picorv32.json')
    shutil.copy2(HERE, root/'run_test_source.py')
    shutil.copy2(HERE, root/'test_m2_picorv32_normalized_fetch_live.py')
    mem_kib = int(re.search(r'MemAvailable:\s+(\d+)', Path('/proc/meminfo').read_text()).group(1))
    tmp_free = shutil.disk_usage('/tmp').free
    assert mem_kib * 1024 >= 12 * 1024**3 and tmp_free >= 4 * 1024**3
    command = ['make', '-j1', '-f', str(makefile), 'regression', 'SIM_ARGS=--trace',
               'COCOTB_HDL_TIMEUNIT=1ns', 'COCOTB_HDL_TIMEPRECISION=1ps',
               f'COCOTB_RESULTS_FILE={root / "cocotb.xml"}']
    env = {**os.environ, 'PATH': str(envdir/'bin') + os.pathsep + os.environ['PATH'],
           'PYTHONPATH': str(root) + os.pathsep + str(ROOT) + os.pathsep + os.environ.get('PYTHONPATH', ''),
           'M2_NORMALIZED_FETCH_LOG': str(root/'live.jsonl')}
    import_check = subprocess.run(
        [str(envdir/'bin/python'), '-c',
         'import importlib; m=importlib.import_module("test_m2_picorv32_normalized_fetch_live"); '
         'assert m.cocotb is not None; print(m.__file__)'],
        cwd=root, env=env, capture_output=True, text=True, timeout=15)
    (root/'import_preflight.log').write_text(import_check.stdout + import_check.stderr)
    assert import_check.returncode == 0 and import_check.stdout.strip() == str(root/'test_m2_picorv32_normalized_fetch_live.py')
    timed = ['/usr/bin/time', '-v', '-o', str(root/'time.log'), *command]
    try:
        with (root/'stdout.log').open('wb') as out, (root/'stderr.log').open('wb') as err:
            proc = subprocess.run(timed, cwd=root, env=env, stdout=out, stderr=err, timeout=90)
        code = proc.returncode
    except subprocess.TimeoutExpired:
        code = 'timeout'
    xml = root/'cocotb.xml'
    suite = ET.parse(xml).getroot().find('testsuite') if xml.exists() else None
    rows = [json.loads(line) for line in (root/'live.jsonl').read_text().splitlines()] if (root/'live.jsonl').exists() else []
    argv = [json.loads(line) for line in (root/'frontend_argv.jsonl').read_text().splitlines()] if (root/'frontend_argv.jsonl').exists() else []
    time_text = (root/'time.log').read_text() if (root/'time.log').exists() else ''
    elapsed = re.search(r'Elapsed \(wall clock\) time .*?: (\S+)', time_text)
    rss = re.search(r'Maximum resident set size \(kbytes\): (\d+)', time_text)
    artifacts = {p.name: _artifact(p) for p in root.iterdir() if p.is_file()}
    excerpt = {'scratch_root': str(root), 'pins': {k: {'path': str(p), 'sha256': d} for k, (p, d) in pins.items()},
               'source_head': '87c89acc18994c8cf9a2311e871818e87d304568',
               'tool_versions': {'verilator': '5.054', 'cocotb': '2.1.0'},
               'case_sha256': sha(HERE), 'datapath_sha256': sha(ROOT/'src/Datapath.py'),
               'reader_sha256': sha(ROOT/'src/live_observation_reader.py'),
               'contract_sha256': sha(ROOT/'src/observation_contract.py'),
               'makefile_sha256': sha(makefile), 'launcher_sha256': sha(launcher),
               'make_argv': command, 'frontend_argv': argv,
               'import_preflight': {'exit_code': import_check.returncode, 'module_path': import_check.stdout.strip()},
               'artifacts': artifacts, 'preflight': {'mem_available_bytes': mem_kib*1024, 'tmp_available_bytes': tmp_free},
               'resource': {'wall_time': elapsed.group(1) if elapsed else None, 'peak_process_rss_kib': int(rss.group(1)) if rss else None,
                            'peak_scratch_bytes': None, 'final_scratch_bytes': sum(p.stat().st_size for p in root.rglob('*') if p.is_file())},
               'reset_edges': [r for r in rows if r['kind'] == 'reset_edge'],
               'reset_release': [r for r in rows if r['kind'] == 'reset_release'],
               'accepted_fetches': [r for r in rows if r['kind'] == 'accepted_fetch'],
               'live': [r for r in rows if r['kind'] == 'live'],
               'consumer': [r for r in rows if r['kind'] == 'consumer'],
               'result': {'exit_code': code, 'xml': {k: suite.get(k) for k in ('tests','failures','errors','skipped')} if suite is not None else None}}
    EXCERPT.write_text(json.dumps(excerpt, indent=2) + '\n')
    assert code == 0 and excerpt['result']['xml'] == {'tests':'1','failures':'0','errors':'0','skipped':'0'}, f'first run failed: {root}'
    assert len(excerpt['reset_edges']) == 2 and excerpt['reset_edges'][0]['time_ps'] == 5000 and excerpt['reset_edges'][1]['time_ps'] == 15000
    assert excerpt['reset_release'][0]['time_ps'] == 20000
    fetches = [f for f in excerpt['accepted_fetches'] if f['address'] in (0,4) and f['mem_instr'] == 1]
    assert len(fetches) == 2 and [f['address'] for f in fetches] == [0,4]
    assert len(excerpt['live']) == 2 and [r['address'] for r in excerpt['live']] == [0,4]
    assert all(r['candidate']['phase_verified'] and r['selection']['selected_source'] == 'live' for r in excerpt['live'])
    assert len(excerpt['consumer']) == 2 and [r['normalized_address'] for r in excerpt['consumer']] == [0,4]
    assert all(r['signature_events'] == [] and r['raw_address_accessed'] is False for r in excerpt['consumer'])
    assert all(f['edge_time_ps'] <= 10**6 and f['cycle'] < 100 for f in fetches)
    compiles = [a for a in argv if '-cc' in a]
    assert len(compiles) == 1
    assert [x for x in compiles[0] if x.startswith('/') and x.endswith(('.v','.sv'))] == [
        str(SOURCE), '/home/gabcro/Code/Processor_CI/wrappers/internal/ahblite_to_wishbone.sv',
        '/home/gabcro/Code/Processor_CI/wrappers/internal/axi4lite_to_wishbone.sv',
        '/home/gabcro/Code/Processor_CI/wrappers/internal/axi4_to_wishbone.sv', str(WRAPPER)]
    assert compiles[0][compiles[0].index('--top-module')+1] == 'processorci_top'
    assert [x for x in compiles[0] if x.startswith('-D')] == ['-DSIMULATION']
    assert all(compiles[0].count(flag) == 1 for flag in ('--vpi','--public-flat-rw','--trace','--trace-structs','--trace-underscore','--trace-fst'))
