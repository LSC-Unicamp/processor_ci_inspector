"""Opt-in, single-build F03x startup-order diagnostic."""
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
from cocotb.triggers import RisingEdge, Timer

WORDS = [int(x, 16) for x in os.environ['F03X_PROBE_WORDS'].split(',')]
OUT = Path(os.environ['F03X_ARTIFACTS'])
NOP = 0x00000013

def val(handle):
    try:
        return int(handle.value)
    except Exception:
        return None

def handle(dut, name):
    try:
        return getattr(dut, name)
    except Exception:
        return None

async def driver(dut, state):
    # Same post-rising-edge ACK/address/data policy as regfile_write_instr_mem_driver.
    while True:
        await RisingEdge(dut.sys_clk)
        await Timer(0.001, unit='ns')
        dut.core_ack.value = 1
        imem = handle(dut, 'imem_fetch_addr')
        addr = val(imem if imem is not None else dut.core_addr)
        if addr is None:
            word = NOP
        else:
            transaction_ok = (handle(dut, 'imem_fetch_addr') is not None or
                              val(dut.core_stb) == 1)
            if state['base'] is None and transaction_ok:
                state['base'] = addr & ~3
            rel = addr - state['base'] if state['base'] is not None else addr
            word = WORDS[rel // 4] if rel % 4 == 0 and 0 <= rel // 4 < len(WORDS) else NOP
        dut.core_data_in.value = word
        if handle(dut, 'core_data_in_hi') is not None:
            rel_hi = rel + 4 if addr is not None else None
            dut.core_data_in_hi.value = (WORDS[rel_hi // 4] if rel_hi is not None and
                rel_hi % 4 == 0 and 0 <= rel_hi // 4 < len(WORDS) else NOP)

async def edge(dut, cycle, state):
    await RisingEdge(dut.sys_clk)
    # Inputs here are the offer visible at this edge, before the post-edge driver write.
    pre_base = state['base']
    pre = {'cyc': val(dut.core_cyc), 'stb': val(dut.core_stb),
           'addr': val(dut.core_addr), 'external_ack': val(dut.core_ack),
           'external_data': val(dut.core_data_in)}
    await Timer(0.003, unit='ns')
    active = pre['cyc'] == 1 and pre['stb'] == 1
    relative = pre['addr'] - pre_base if pre_base is not None and pre['addr'] is not None else None
    served = pre['external_data'] if active and pre['external_ack'] == 1 else None
    rvalid = val(handle(dut, 'core_ack_mux'))
    rdata = val(handle(dut, 'core_data_in_mux'))
    row = {'cycle': cycle, 'reset': val(dut.rst_n), **pre,
           'runtime_base': pre_base, 'post_runtime_base': state['base'], 'relative': relative,
           'post_external_ack': val(dut.core_ack),
           'post_external_data': val(dut.core_data_in),
           'qualified_served_word': served, 'rvalid': rvalid, 'rdata': rdata,
           'jal_at_core_response': rvalid == 1 and rdata == WORDS[11]}
    return row

async def run(dut, mode):
    dut.rst_n.value = 0
    dut.core_ack.value = 0
    dut.core_data_in.value = NOP
    dut.data_mem_ack.value = 0
    dut.data_mem_data_in.value = 0
    clock_task = cocotb.start_soon(Clock(dut.sys_clk, 10, unit='ns').start())
    state = {'base': None}
    task = cocotb.start_soon(driver(dut, state)) if mode == 'before_reset' else None
    rows = []
    # Five rising edges during the exact 50 ns reset interval.
    for cycle in range(-5, 0):
        rows.append(await edge(dut, cycle, state))
    await Timer(4.997, unit='ns')
    dut.rst_n.value = 1
    if mode == 'after_reset':
        task = cocotb.start_soon(driver(dut, state))
    first_loop = None
    first_core_jal = None
    served = []
    for cycle in range(2000):
        row = await edge(dut, cycle, state)
        if row['qualified_served_word'] is not None:
            served.append({'cycle': cycle, 'relative': row['relative'],
                           'word': row['qualified_served_word']})
        if row['relative'] == 0x2c and row['qualified_served_word'] == WORDS[11] and first_loop is None:
            first_loop = cycle
        if row['jal_at_core_response'] and first_core_jal is None:
            first_core_jal = cycle
        if cycle < 90 or row['qualified_served_word'] is not None and row['relative'] == 0x2c or cycle % 200 == 0:
            if len(rows) < 300:
                rows.append(row)
        if first_loop is not None and cycle - first_loop >= 8:
            break
    task.cancel()
    clock_task.cancel()
    result = {'mode': mode, 'cycles': cycle + 1, 'runtime_base': state['base'],
              'qualified_loop_cycle': first_loop, 'core_response_jal_cycle': first_core_jal,
              'timeout_2000': first_loop is None, 'served': served[:80], 'events': rows}
    (OUT / (mode + '.json')).write_text(json.dumps(result, indent=2) + '\n')
    print('STARTUP_RESULT ' + json.dumps({k: result[k] for k in
          ('mode', 'cycles', 'runtime_base', 'qualified_loop_cycle', 'core_response_jal_cycle', 'timeout_2000')}), flush=True)

@cocotb.test()
async def before_reset(dut):
    await run(dut, 'before_reset')

@cocotb.test()
async def after_reset(dut):
    await run(dut, 'after_reset')
'''


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_f03x_startup_order(tmp_path):
    if os.environ.get('RUN_F03X_STARTUP_ORDER') != '1':
        pytest.skip('set RUN_F03X_STARTUP_ORDER=1')
    start = time.monotonic()
    import cocotb
    assert cocotb.__version__ == '2.1.0'
    assert subprocess.check_output(['ghdl', '--version'], text=True).startswith('GHDL 6.0.0 ')
    assert sha(HANDOFF) == '3d03a28d0a3763df72580cae4ec60275bad7fbc9b18378aa5eef4f184bf636a6'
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
    (tmp_path / 'f03x_startup_probe.py').write_text(PROBE)
    rows = ['SIM := ghdl', 'TOPLEVEL_LANG := vhdl', 'TOPLEVEL_LIBRARY := work',
            'COCOTB_TOPLEVEL := processorci_top', 'COCOTB_TEST_MODULES := f03x_startup_probe',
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
    modes = ('before_reset', 'after_reset')
    assert all((tmp_path / (mode + '.json')).is_file() for mode in modes)
    data = {mode: json.loads((tmp_path / (mode + '.json')).read_text()) for mode in modes}
    left, right = (data[mode]['events'] for mode in modes)
    keys = ('reset', 'cyc', 'stb', 'addr', 'runtime_base', 'external_ack',
            'external_data', 'qualified_served_word', 'rvalid', 'rdata')
    first = next(({'cycle': a['cycle'], 'before_reset': {k: a[k] for k in keys},
                   'after_reset': {k: b[k] for k in keys}}
                  for a, b in zip(left, right)
                  if a['cycle'] >= -4 and any(a[k] != b[k] for k in keys)), None)
    (tmp_path / 'comparison.json').write_text(json.dumps({'first_divergence': first,
        'before_reset_loop': data['before_reset']['qualified_loop_cycle'],
        'after_reset_loop': data['after_reset']['qualified_loop_cycle'],
        'before_reset_core_response_jal': data['before_reset']['core_response_jal_cycle'],
        'after_reset_core_response_jal': data['after_reset']['core_response_jal_cycle']}, indent=2) + '\n')
    assert first is not None and first['cycle'] == -4
    assert all(data[mode]['qualified_loop_cycle'] == 34 for mode in modes)
    assert all(data[mode]['core_response_jal_cycle'] == 34 for mode in modes)
    assert all(data[mode]['cycles'] <= 2000 for mode in modes)
    assert all(len(data[mode]['events']) <= 300 for mode in modes)
    assert all(data[mode]['events'][0]['reset'] == 0 for mode in modes)
    assert time.monotonic() - start <= 180, f'fixture exceeded wall cap; artifacts={tmp_path}'
