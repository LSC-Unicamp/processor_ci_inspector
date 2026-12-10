"""Opt-in, one-attempt pinned F03x NVC/Cocotb transaction diagnostic."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree

import pytest

BENCH = Path('/home/gabcro/Code/Processor_CI/RV-Bench')
WRAPPER = Path('/home/gabcro/orca/workspaces/processor_ci_wrapper/wrapper-foundation')
HANDOFF = WRAPPER / 'docs/f03x-ack-response-2026-12-10.json'
ORACLE = Path(__file__).parent / 'fixtures/f03x_hdl3c_oracle.json'
NVC_GLOBAL = '--std=2008'
NVC_ANALYSIS = '--relaxed'
HANDOFF_SHA256 = '3d03a28d0a3763df72580cae4ec60275bad7fbc9b18378aa5eef4f184bf636a6'

PROBE = r'''import os
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, ReadOnly

WORDS = [int(x, 16) for x in os.environ['F03X_WORDS'].split(',')]

def value(sig):
    try:
        return int(sig.value)
    except ValueError:
        raise AssertionError(f'unknown {sig._name}: {sig.value}')

def request(dut, prefix):
    cyc, stb = value(getattr(dut, prefix + 'cyc')), value(getattr(dut, prefix + 'stb'))
    if cyc != 1 or stb != 1:
        return None
    return tuple(value(getattr(dut, prefix + name)) for name in ('we', 'sel', 'addr'))

@cocotb.test()
async def diagnostic(dut):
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
    memory = {i * 4: word for i, word in enumerate(WORDS)}
    last_i = None
    last_d = None
    offered = set()
    store = None
    readback = None
    progress = False
    internal_unobserved = False
    for n in range(300):
        await FallingEdge(dut.sys_clk)
        ireq = request(dut, 'core_')
        dreq = request(dut, 'data_mem_')
        ioffer = None
        doffer = None
        if ireq is not None:
            we, sel, addr = ireq
            assert we == 0 and sel == 15, f'FETCH_FIELD n={n} {ireq}'
            assert addr % 4 == 0 and addr in memory and addr <= 28, f'FETCH_RANGE n={n} addr={addr:#x}'
            if ireq != last_i:
                ioffer = (addr, memory[addr])
                dut.core_ack.value = 1
                dut.core_data_in.value = memory[addr]
                offered.add(ioffer)
                print(f'FETCH_OFFER n={n} addr={addr:#04x} word={memory[addr]:08x}', flush=True)
            else:
                dut.core_ack.value = 0
        else:
            dut.core_ack.value = 0
        last_i = ireq
        if dreq is not None:
            we, sel, addr = dreq
            data = value(dut.data_mem_data_out) if we else None
            signature = (we, sel, addr, data)
            assert addr % 4 == 0, f'DATA_UNALIGNED n={n} {signature}'
            if signature != last_d:
                if we:
                    assert signature == (1, 15, 0x3c, 5), f'DATA_WRITE_MISMATCH n={n} {signature}'
                    assert store is None, f'DUPLICATE_STORE n={n}'
                    # One accepted write transaction, byte enables applied to independent backing state.
                    prior = memory.get(addr, 0)
                    mask = sum(0xff << (8 * lane) for lane in range(4) if sel & (1 << lane))
                    memory[addr] = (prior & ~mask) | (data & mask)
                    readback = memory[0x3c]
                    store = n
                    print(f'STORE_EFFECT n={n} addr=0x3c sel=0xf data={data} readback={readback}', flush=True)
                else:
                    assert addr in memory, f'DATA_READ_RANGE n={n} addr={addr:#x}'
                    dut.data_mem_data_in.value = memory[addr]
                dut.data_mem_ack.value = 1
                doffer = signature
                print(f'DATA_OFFER n={n} {signature}', flush=True)
            else:
                dut.data_mem_ack.value = 0
        else:
            dut.data_mem_ack.value = 0
        last_d = signature if dreq is not None else None
        await RisingEdge(dut.sys_clk)
        await ReadOnly()
        # The checked overlay registers ACK and data; GHDL may hide internal core pins.
        if ioffer:
            try:
                valid = value(dut.core_ack_mux)
                data = value(dut.core_data_in_mux)
            except AttributeError:
                internal_unobserved = True
                print(f'INTERNAL_UNOBSERVED n={n} instruction', flush=True)
            else:
                assert (valid, data) == (1, ioffer[1]), f'INSTR_REGISTERED_MISMATCH n={n} {(valid, data)}'
                print(f'INSTR_REGISTERED n={n} word={data:08x}', flush=True)
        if doffer:
            try:
                valid = value(dut.data_mem_ack_mux)
            except AttributeError:
                internal_unobserved = True
                print(f'INTERNAL_UNOBSERVED n={n} data', flush=True)
            else:
                assert valid == 1, f'DATA_REGISTERED_MISMATCH n={n} valid={valid}'
                print(f'DATA_REGISTERED n={n}', flush=True)
        if store is not None and n > store and ioffer and ioffer[0] != 0x10:
            progress = True
            print(f'POST_STORE_FETCH n={n} addr={ioffer[0]:#x} word={ioffer[1]:08x}', flush=True)
        if {(0, 0x00500593), (0x10, 0x02b02e23)} <= offered and store is not None and readback == 5 and progress:
            assert not internal_unobserved, 'DIAGNOSTIC_PARTIAL internal registered response pins unobservable'
            print(f'DIAGNOSTIC_PASS n={n} fetch_pairs={sorted(offered)} store={store} readback={readback} progress={progress}', flush=True)
            return
    raise AssertionError(f'DIAGNOSTIC_PARTIAL timeout=300 fetch_pairs={sorted(offered)} store={store} readback={readback} progress={progress}')
'''


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_f03x_nvc_diagnostic(tmp_path):
    if os.environ.get('RUN_F03X_NVC_DIAGNOSTIC') != '1':
        pytest.skip('set RUN_F03X_NVC_DIAGNOSTIC=1')
    import cocotb
    assert cocotb.__version__ == '2.1.0'
    nvc_banner = subprocess.check_output(['/usr/bin/nvc', '--version'], text=True)
    assert nvc_banner.startswith('nvc 1.23.1 ')
    assert sha(HANDOFF) == HANDOFF_SHA256, 'accepted 18082a6 timing handoff changed'
    handoff = json.loads(HANDOFF.read_text())
    oracle = json.loads(ORACLE.read_text())
    pins = handoff['pins']
    core = BENCH / 'cores/F03x'
    config = BENCH / 'config/cores/F03x.json'
    overlay = BENCH / 'overlay/F03x/wrappers/F03x.vhd'
    patch = BENCH / 'overlay/_repos/F03x/patches/F03x.patch'
    image = WRAPPER / 'internal/memory.hex'
    assert subprocess.check_output(['git', '-C', str(BENCH), 'rev-parse', 'HEAD'], text=True).strip() == 'bc479527debe00bee704f16a86b2ae739114adad'
    assert subprocess.check_output(['git', '-C', str(core), 'rev-parse', 'HEAD'], text=True).strip() == pins['source_revision'] == oracle['source_revision']
    for path, digest in ((config, pins['config_sha256']), (overlay, pins['overlay_sha256']), (patch, pins['patch_sha256']), (image, oracle['image_sha256'])):
        assert sha(path) == digest, f'pin mismatch: {path}'
    files = json.loads(config.read_text())['files']
    assert files == pins['selected_files']
    assert len(files) == 9 and len(set(files)) == 9
    assert json.loads(config.read_text())['inspector_simulator'] == 'nvc'
    assert json.loads(config.read_text())['language_version'] == '08'
    assert json.loads(config.read_text())['extra_flags'] == ['-frelaxed', '-Wno-hide', '-fsynopsys', '--latches']
    assert json.loads(config.read_text())['simulation_extra_flags'] == ['-DPIPELINED_WISHBONE']
    assert handoff['reviewed_translation']['PIPELINED_WISHBONE'] is True
    for name, digest in pins['selected_source_sha256'].items():
        assert sha(core / name) == digest
    words = [int(x['word'], 16) for x in oracle['words']]
    assert [int(line.strip(), 16) for line in image.read_text().splitlines() if line.strip()] == words
    source = tmp_path / 'source'
    shutil.copytree(core, source, ignore=shutil.ignore_patterns('.git'))
    subprocess.run(['patch', '-p1', '-i', str(patch)], cwd=source, text=True, capture_output=True, timeout=10, check=True)
    for name, digest in handoff['private_patched_source_sha256'].items():
        assert sha(source / name) == digest
    wrapper = tmp_path / 'F03x.vhd'
    shutil.copy2(overlay, wrapper)
    (tmp_path / 'f03x_probe.py').write_text(PROBE)
    makefile = tmp_path / 'Makefile'
    rows = [
        'SIM := nvc', 'TOPLEVEL_LANG := vhdl', 'TOPLEVEL_LIBRARY := work',
        'COCOTB_TOPLEVEL := processorci_top', 'COCOTB_TEST_MODULES := f03x_probe',
        'VHDL_SOURCES := ' + str(wrapper), 'EXTRA_ARGS := ' + NVC_GLOBAL,
        'COMPILE_ARGS := ' + NVC_ANALYSIS,
        'SIM_ARGS := -gPIPELINED_WISHBONE=true', 'SIM_BUILD := sim_build',
        'CUSTOM_COMPILE_DEPS += pinned_sources',
        'include $(shell cocotb-config --makefiles)/Makefile.sim',
        # NVC's default VHDL identifier case folding is needed by the pinned
        # Program_Counter entity / Program_counter architecture pair.
        'PRESERVE_CASE :=',
        'pinned_sources: | $(SIM_BUILD)',
    ]
    rows += ['\t/usr/bin/nvc $(EXTRA_ARGS) --work=work:$(SIM_BUILD)/work -L $(SIM_BUILD) -a ' + str(source / name) + ' $(COMPILE_ARGS)' for name in files]
    makefile.write_text('\n'.join(rows) + '\n')
    xml = tmp_path / 'cocotb.xml'
    argv = ['make', '-j1', '-f', str(makefile), 'regression', f'COCOTB_RESULTS_FILE={xml}']
    (tmp_path / 'argv.json').write_text(json.dumps({'make': argv, 'nvc': '/usr/bin/nvc', 'nvc_banner': nvc_banner, 'global_flags': NVC_GLOBAL, 'analysis_flags': NVC_ANALYSIS, 'generic': '-gPIPELINED_WISHBONE=true', 'sources': files, 'library': 'work'}, indent=2))
    env = {**os.environ, 'PATH': str(Path(sys.executable).parent) + os.pathsep + os.environ['PATH'], 'PYTHONPATH': str(tmp_path), 'F03X_WORDS': ','.join(f'{w:08x}' for w in words), 'NVC_BIN_DIR': '/usr/bin'}
    try:
        result = subprocess.run(argv, cwd=tmp_path, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=180)
    except subprocess.TimeoutExpired as exc:
        (tmp_path / 'attempt.log').write_bytes(exc.stdout or b'')
        pytest.fail(f'WALL_TIMEOUT 180s artifacts={tmp_path}')
    (tmp_path / 'attempt.log').write_text(result.stdout)
    assert result.returncode == 0, f'NVC_FRONTEND_FAILURE compile/elaboration/run stopped; artifacts={tmp_path}; tail={result.stdout[-3000:]}'
    assert xml.is_file(), f'HARNESS_ERROR no XML; artifacts={tmp_path}; tail={result.stdout[-3000:]}'
    root = ElementTree.parse(xml).getroot()
    cases = root.findall('.//testcase')
    assert 'Initialized cocotb v2.1.0' in result.stdout, f'HARNESS_ERROR wrong Cocotb runtime; artifacts={tmp_path}'
    assert result.returncode == 0 and len(cases) == 1 and not cases[0].findall('failure') and not cases[0].findall('error'), f'DIAGNOSTIC_NOT_PASS artifacts={tmp_path}; tail={result.stdout[-5000:]}'
    assert 'DIAGNOSTIC_PASS' in result.stdout, f'HARNESS_ERROR missing verdict; artifacts={tmp_path}'
