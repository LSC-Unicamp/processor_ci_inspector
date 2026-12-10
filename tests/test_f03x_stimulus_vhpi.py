"""Opt-in, single-build F03x stimulus and VHPI discrimination."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from xml.etree import ElementTree

import pytest

ROOT = Path(__file__).resolve().parents[1]
BENCH = Path('/home/gabcro/Code/Processor_CI/RV-Bench')
WRAPPER = Path('/home/gabcro/orca/workspaces/processor_ci_wrapper/wrapper-foundation')
HANDOFF = WRAPPER / 'docs/f03x-ack-response-2026-12-10.json'
CHECKED = Path('/tmp/f03x-checked-binding-job-5fcc456e/output/F03x.vhd')
ORACLE = ROOT / 'tests/fixtures/f03x_hdl3c_oracle.json'
FLAGS = '--std=08 -frelaxed -Wno-hide -fsynopsys'
WRAPPER_SHA = 'a7c6dec66126748d8a3a04d40edb3768ff78ac998d38037cd25f9f298a71a575'

PROBE = r'''
import json
import os
from pathlib import Path
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, ReadOnly, Timer

WORDS = [int(x, 16) for x in os.environ['F03X_PROBE_WORDS'].split(',')]
OUT = Path(os.environ['F03X_ARTIFACTS'])

def val(handle):
    try:
        return int(handle.value)
    except Exception:
        return None

def get(handle, name):
    try:
        return getattr(handle, name)
    except Exception:
        return None

def shape(handle):
    row = {'name': str(getattr(handle, '_name', '?')), 'type': str(getattr(handle, '_type', '?')),
           'class': type(handle).__name__}
    for key in ('range', 'left', 'right', 'direction'):
        try:
            row[key] = str(getattr(handle, key))
        except Exception as exc:
            row[key] = 'unavailable: ' + type(exc).__name__
    try:
        row['value'] = str(handle.value)[:100]
        row['readable'] = val(handle) is not None
    except Exception as exc:
        row['value_error'] = type(exc).__name__ + ': ' + str(exc)[:100]
        row['readable'] = False
    try:
        children = list(handle)
        row['children_count'] = len(children)
        row['children'] = [str(getattr(x, '_name', '?')) for x in children[:16]]
    except Exception as exc:
        row['children_error'] = type(exc).__name__ + ': ' + str(exc)[:100]
    return row

def hierarchy(dut):
    targets = ('regfile', 'regfile_int', 'regfile_wire')
    found = []
    queue = [(dut, 'processorci_top', 0)]
    visited = set()
    while queue and len(visited) < 3000:
        obj, path, depth = queue.pop(0)
        ident = id(obj)
        if ident in visited:
            continue
        visited.add(ident)
        name = str(getattr(obj, '_name', '')).lower()
        if any(x in name for x in targets) or ('tmr' in name and ('reg' in name or 'cell' in name)):
            found.append({'path': path, **shape(obj)})
        if depth >= 12:
            continue
        try:
            children = list(obj)
        except Exception:
            continue
        for child in children:
            child_name = str(getattr(child, '_name', '?'))
            queue.append((child, path + '.' + child_name, depth + 1))
    return {'visited': len(visited), 'search_limited': bool(queue), 'found': found,
            'expected': {name: [row['path'] for row in found if row['name'].lower() == name] for name in targets}}

async def run(dut, mode):
    dut.rst_n.value = 0
    dut.core_ack.value = 0
    dut.core_data_in.value = 0
    dut.data_mem_ack.value = 0
    dut.data_mem_data_in.value = 0
    cocotb.start_soon(Clock(dut.sys_clk, 10, unit='ns').start())
    for _ in range(4):
        await RisingEdge(dut.sys_clk)
    await FallingEdge(dut.sys_clk)
    dut.rst_n.value = 1
    visibility = hierarchy(dut)
    rows = []
    served = []
    base = None
    prior_request = None
    pending = False
    loop = None
    for cycle in range(2000):
        await FallingEdge(dut.sys_clk)
        cyc = val(dut.core_cyc)
        stb = val(dut.core_stb)
        addr = val(dut.core_addr)
        active = cyc == 1 and stb == 1
        if active and base is None and addr is not None:
            base = addr & ~3
        relative = addr - base if addr is not None and base is not None else None
        word = WORDS[relative // 4] if relative is not None and relative % 4 == 0 and 0 <= relative // 4 < len(WORDS) else 0x13
        served_word = None
        if mode == 'generic':
            # Same post-rising-edge drive as regfile_write_instr_mem_driver.
            ack = val(dut.core_ack)
        else:
            signature = (addr, cyc, stb) if active else None
            if signature != prior_request:
                pending = False
            ack = int(active and not pending)
            dut.core_ack.value = ack
            dut.core_data_in.value = word if ack else 0x13
            if ack:
                pending = True
                served_word = word
            prior_request = signature
        if mode == 'qualified' and not active:
            prior_request = None
        await RisingEdge(dut.sys_clk)
        await Timer(0.001, unit='ns')
        if mode == 'generic':
            dut.core_ack.value = 1
            dut.core_data_in.value = word
            if active and ack == 1:
                served_word = word
        grant = val(get(dut, 'core_cyc'))
        rvalid = val(get(dut, 'core_ack_mux'))
        rdata = val(get(dut, 'core_data_in_mux'))
        row = {'cycle': cycle, 'time_ns': (cycle + 5) * 10 + 0.001, 'reset': val(dut.rst_n),
               'active': active, 'cyc': cyc, 'stb': stb, 'addr': addr, 'relative': relative,
               'external_ack': ack, 'external_data': val(dut.core_data_in) if mode == 'qualified' else word,
               'qualified_served_word': served_word, 'grant': grant, 'rvalid': rvalid, 'rdata': rdata}
        if served_word is not None:
            served.append({'cycle': cycle, 'relative': relative, 'word': served_word})
            if relative == 0x2c and served_word == WORDS[11] and loop is None:
                loop = cycle
        if cycle < 80 or served_word is not None or relative == 0x2c or cycle % 200 == 0:
            if len(rows) < 400:
                rows.append(row)
        if loop is not None and cycle - loop >= 8:
            break
    result = {'mode': mode, 'cycles': cycle + 1, 'runtime_base': base, 'qualified_loop_cycle': loop,
              'timeout_2000': loop is None, 'served': served[:80], 'events': rows, 'visibility': visibility}
    (OUT / (mode + '.json')).write_text(json.dumps(result, indent=2) + '\n')
    print('STIMULUS_RESULT ' + json.dumps({k: result[k] for k in ('mode', 'cycles', 'runtime_base', 'qualified_loop_cycle', 'timeout_2000')}), flush=True)

@cocotb.test()
async def generic(dut):
    await run(dut, 'generic')

@cocotb.test()
async def qualified(dut):
    await run(dut, 'qualified')
'''


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_f03x_stimulus_vhpi(tmp_path):
    if os.environ.get('RUN_F03X_STIMULUS_VHPI') != '1':
        pytest.skip('set RUN_F03X_STIMULUS_VHPI=1')
    start = time.monotonic()
    import cocotb
    assert cocotb.__version__ == '2.1.0'
    assert subprocess.check_output(['ghdl', '--version'], text=True).startswith('GHDL 6.0.0 ')
    handoff = json.loads(HANDOFF.read_text())
    pins = handoff['pins']
    oracle = json.loads(ORACLE.read_text())
    core = BENCH / 'cores/F03x'
    config = BENCH / 'config/cores/F03x.json'
    patch = BENCH / 'overlay/_repos/F03x/patches/F03x.patch'
    assert subprocess.check_output(['git', '-C', str(core), 'rev-parse', 'HEAD'], text=True).strip() == pins['source_revision'] == oracle['source_revision'] == 'c8d82f8b97530aabd5bd11cbb5dc4f0a9dee8a81'
    assert sha(config) == pins['config_sha256']
    assert sha(patch) == pins['patch_sha256']
    assert sha(CHECKED) == pins['overlay_sha256'] == WRAPPER_SHA
    files = json.loads(config.read_text())['files']
    assert files == pins['selected_files'] and len(files) == 9
    for name, digest in pins['selected_source_sha256'].items():
        assert sha(core / name) == digest
    image = Path(oracle['image_path'])
    assert sha(image) == oracle['image_sha256']
    assert len(oracle['words']) == 8
    assert [int(line, 16) for line in image.read_text().splitlines() if line.strip()] == [int(row['word'], 16) for row in oracle['words']]
    sys.path.insert(0, str(ROOT))
    from src.regfile_finder import build_regfile_write_program
    metadata = build_regfile_write_program(max_cycles=2000)
    program = metadata['program']
    assert metadata['program_name'] == 'regfile_write_probe_v1'
    assert sorted(program) == list(range(0, 0x30, 4)) and metadata['loop_pc'] == 0x2c
    words = [program[i] for i in range(0, 0x30, 4)]
    source = tmp_path / 'source'
    shutil.copytree(core, source, ignore=shutil.ignore_patterns('.git'))
    subprocess.run(['patch', '-p1', '-i', str(patch)], cwd=source, capture_output=True, text=True, timeout=10, check=True)
    for name, digest in handoff['private_patched_source_sha256'].items():
        assert sha(source / name) == digest
    wrapper = tmp_path / 'F03x.vhd'
    shutil.copy2(CHECKED, wrapper)
    assert sha(wrapper) == WRAPPER_SHA
    (tmp_path / 'f03x_stimulus_probe.py').write_text(PROBE)
    rows = ['SIM := ghdl', 'TOPLEVEL_LANG := vhdl', 'TOPLEVEL_LIBRARY := work',
            'COCOTB_TOPLEVEL := processorci_top', 'COCOTB_TEST_MODULES := f03x_stimulus_probe',
            'VHDL_SOURCES := ' + str(wrapper), 'GHDL_ARGS := ' + FLAGS,
            'SIM_ARGS := -gPIPELINED_WISHBONE=true', 'SIM_BUILD := sim_build',
            'CUSTOM_COMPILE_DEPS += pinned_sources',
            'include $(shell cocotb-config --makefiles)/Makefile.sim',
            'pinned_sources: | $(SIM_BUILD)']
    rows += ['\tghdl -a $(GHDL_ARGS) --workdir=$(SIM_BUILD) -P$(SIM_BUILD) --work=work ' + str(source / name) for name in files]
    (tmp_path / 'Makefile').write_text('\n'.join(rows) + '\n')
    xml = tmp_path / 'cocotb.xml'
    argv = ['make', '-j1', '-f', str(tmp_path / 'Makefile'), 'regression', f'COCOTB_RESULTS_FILE={xml}']
    (tmp_path / 'command.json').write_text(json.dumps({'argv': argv, 'source_order': files, 'flags': FLAGS,
         'generic': '-gPIPELINED_WISHBONE=true', 'wrapper_sha256': WRAPPER_SHA,
         'probe_words': [f'{w:08x}' for w in words], 'oracle_image_sha256': oracle['image_sha256']}, indent=2) + '\n')
    env = {**os.environ, 'PATH': str(Path(sys.executable).parent) + os.pathsep + os.environ['PATH'],
           'PYTHONPATH': str(tmp_path), 'F03X_PROBE_WORDS': ','.join(f'{w:08x}' for w in words),
           'F03X_ARTIFACTS': str(tmp_path), 'PYTHONDONTWRITEBYTECODE': '1'}
    timeout = max(1, int(180 - (time.monotonic() - start) - 2))
    try:
        result = subprocess.run(argv, cwd=tmp_path, env=env, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, timeout=timeout)
        (tmp_path / 'attempt.log').write_text(result.stdout)
        (tmp_path / 'disposition.json').write_text(json.dumps({'returncode': result.returncode,
            'wall_timeout': False, 'elapsed_seconds': time.monotonic() - start}, indent=2) + '\n')
    except subprocess.TimeoutExpired as exc:
        (tmp_path / 'attempt.log').write_bytes(exc.stdout or b'')
        (tmp_path / 'disposition.json').write_text(json.dumps({'returncode': None, 'wall_timeout': True,
            'elapsed_seconds': time.monotonic() - start}, indent=2) + '\n')
        pytest.fail(f'bounded wall timeout; artifacts={tmp_path}')
    commands = [line.strip().rstrip('\\').strip() for line in result.stdout.splitlines()
                if line.lstrip().startswith(('ghdl ', '/usr/bin/ghdl '))]
    (tmp_path / 'actual_ghdl_argv.txt').write_text('\n'.join(commands) + '\n')
    assert xml.is_file(), f'no XML; artifacts={tmp_path}; tail={result.stdout[-2000:]}'
    cases = ElementTree.parse(xml).getroot().findall('.//testcase')
    assert result.returncode == 0 and len(cases) == 2 and all(not case.findall('failure') and not case.findall('error') for case in cases), f'simulator or probe failed; artifacts={tmp_path}; tail={result.stdout[-3000:]}'
    assert all((tmp_path / (mode + '.json')).is_file() for mode in ('generic', 'qualified'))
    data = {mode: json.loads((tmp_path / (mode + '.json')).read_text()) for mode in ('generic', 'qualified')}
    left, right = data['generic']['events'], data['qualified']['events']
    keys = ('active', 'relative', 'external_ack', 'external_data', 'qualified_served_word', 'rvalid', 'rdata')
    first = next(({'cycle': a['cycle'], 'generic': {k: a[k] for k in keys},
                   'qualified': {k: b[k] for k in keys}} for a, b in zip(left, right)
                  if any(a[k] != b[k] for k in keys)), None)
    (tmp_path / 'comparison.json').write_text(json.dumps({'first_divergence': first,
        'generic_loop': data['generic']['qualified_loop_cycle'],
        'qualified_loop': data['qualified']['qualified_loop_cycle']}, indent=2) + '\n')
    assert first is not None and first['cycle'] == 0
    assert data['generic']['qualified_loop_cycle'] == 33
    assert data['qualified']['qualified_loop_cycle'] == 33
    generic_loop = next(row for row in left if row['cycle'] == 33)
    qualified_loop = next(row for row in right if row['cycle'] == 33)
    # Both modes offer the JAL at an active request, but only the qualified
    # pre-edge drive has that word in the registered response on this cycle.
    assert generic_loop['active'] and qualified_loop['active']
    assert generic_loop['relative'] == qualified_loop['relative'] == 0x2c
    assert generic_loop['qualified_served_word'] == qualified_loop['qualified_served_word'] == words[11]
    assert generic_loop['rdata'] == 0x13
    assert qualified_loop['rdata'] == words[11]
    assert all(not data[mode]['visibility']['expected'][name]
               for mode in ('generic', 'qualified')
               for name in ('regfile', 'regfile_int', 'regfile_wire'))
    assert time.monotonic() - start <= 180, f'fixture exceeded wall cap; artifacts={tmp_path}'
