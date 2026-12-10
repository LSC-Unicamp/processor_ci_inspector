"""Opt-in, one-attempt F03x core-config/v1 1.2.0 normal CLI audit."""

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
BENCH = Path('/home/gabcro/Code/Processor_CI/RV-Bench')
HANDOFF = Path('/home/gabcro/orca/workspaces/processor_ci_wrapper/wrapper-foundation/docs/f03x-ack-response-2026-12-10.json')
ORACLE = ROOT / 'tests/fixtures/f03x_hdl3c_oracle.json'
CHECKED = Path('/tmp/f03x-checked-binding-job-5fcc456e/output/F03x.vhd')
EXPECTED_WRAPPER_SHA = 'a7c6dec66126748d8a3a04d40edb3768ff78ac998d38037cd25f9f298a71a575'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_f03x_normal_v12_one_attempt(tmp_path):
    if os.environ.get('RUN_F03X_NORMAL_V12') != '1':
        pytest.skip('set RUN_F03X_NORMAL_V12=1 for the bounded normal CLI audit')

    import cocotb
    assert cocotb.__version__ == '2.1.0'
    assert subprocess.check_output(['ghdl', '--version'], text=True).startswith('GHDL 6.0.0 ')
    handoff = json.loads(HANDOFF.read_text())
    pins = handoff['pins']
    oracle = json.loads(ORACLE.read_text())
    config = BENCH / 'config/cores/F03x.json'
    patch = BENCH / 'overlay/_repos/F03x/patches/F03x.patch'
    original = BENCH / 'cores/F03x'
    image = Path(oracle['image_path'])
    assert subprocess.check_output(['git', '-C', str(original), 'rev-parse', 'HEAD'], text=True).strip() == pins['source_revision'] == oracle['source_revision']
    for path, digest in ((config, pins['config_sha256']), (patch, pins['patch_sha256']),
                         (CHECKED, pins['overlay_sha256']), (image, oracle['image_sha256'])):
        assert sha(path) == digest, f'pin mismatch: {path}'
    assert pins['overlay_sha256'] == EXPECTED_WRAPPER_SHA
    authored = json.loads(config.read_text())
    assert authored['files'] == pins['selected_files']
    assert authored['top_module'] == 'klessydra_f0_3th_core'
    assert authored['inspector_simulator'] == 'nvc'
    assert authored['extra_flags'] == ['-frelaxed', '-Wno-hide', '-fsynopsys', '--latches']
    assert authored['simulation_extra_flags'] == ['-DPIPELINED_WISHBONE']
    for name, digest in pins['selected_source_sha256'].items():
        assert sha(original / name) == digest
    assert [int(line, 16) for line in image.read_text().splitlines() if line.strip()] == [int(row['word'], 16) for row in oracle['words']]

    prepared = tmp_path / 'prepared'
    source = prepared / 'F03x'
    shutil.copytree(original, source, ignore=shutil.ignore_patterns('.git'))
    subprocess.run(['patch', '-p1', '-i', str(patch)], cwd=source,
                   text=True, capture_output=True, timeout=10, check=True)
    for name, digest in handoff['private_patched_source_sha256'].items():
        assert sha(source / name) == digest
    wrappers = tmp_path / 'wrappers'
    wrappers.mkdir()
    shutil.copy2(CHECKED, wrappers / 'F03x.vhd')
    assert sha(wrappers / 'F03x.vhd') == EXPECTED_WRAPPER_SHA

    document = {
        'kind': 'core-config', 'schema_version': '1.2.0',
        'config_key': 'F03x', 'name': 'F03x', 'folder': 'F03x',
        'repository': authored['repository'], 'source_revision': pins['source_revision'],
        'source_sets': {'files': [{'file': name, 'library': 'work'} for name in authored['files']]},
        'elaboration': {'top': authored['top_module']},
        'tool_options': {'simulation': {'flags': {'ghdl': ['--std=08', '-frelaxed', '-Wno-hide', '-fsynopsys']}}},
        'integration': {'wrapper': {'vhdl_generics': {'PIPELINED_WISHBONE': True}}},
    }
    config_path = tmp_path / 'F03x.json'
    config_path.write_text(json.dumps(document, indent=2) + '\n')
    output = tmp_path / 'output'
    argv = [sys.executable, str(ROOT / 'src/main.py'), '--input-format', 'neutral',
            '--single-processor', 'F03x', '--dir', str(prepared), '--config', str(config_path),
            '--output', str(output), '--top', str(wrappers), '--frontend', 'ghdl',
            '--source-revision', pins['source_revision'], '--core-timeout', '150',
            '--core-idle-timeout', '60']
    (tmp_path / 'cli_argv.json').write_text(json.dumps(argv, indent=2) + '\n')
    env = {**os.environ, 'PATH': str(Path(sys.executable).parent) + os.pathsep + os.environ['PATH'],
           'PYTHONDONTWRITEBYTECODE': '1',
           'PYTHONPATH': '/home/gabcro/Code/Processor_CI/processor_ci_configuration_contracts/src'}
    try:
        result = subprocess.run(argv, cwd=tmp_path, env=env, text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                timeout=175, check=False)
        (tmp_path / 'cli_exit.json').write_text(json.dumps({'returncode': result.returncode, 'wall_timeout': False}, indent=2) + '\n')
    except subprocess.TimeoutExpired as exc:
        (tmp_path / 'cli_stdout.log').write_bytes(exc.stdout or b'')
        (tmp_path / 'cli_stderr.log').write_bytes(exc.stderr or b'')
        (tmp_path / 'cli_exit.json').write_text(json.dumps({'returncode': None, 'wall_timeout': True}, indent=2) + '\n')
        pytest.fail(f'external wall timeout after 175 seconds; artifacts={tmp_path}')
    (tmp_path / 'cli_stdout.log').write_text(result.stdout)
    (tmp_path / 'cli_stderr.log').write_text(result.stderr)
    report = output / 'F03x/F03x_labels.json'
    assert report.is_file(), f'no report; artifacts={tmp_path}; stderr={result.stderr[-2000:]}'
    labels = json.loads(report.read_text())['F03x']
    invocations = labels['simulation']['frontend_invocations']
    (tmp_path / 'frontend_invocations.json').write_text(json.dumps(invocations, indent=2) + '\n')

    # This fixture records the observed normal-route boundary. A passing
    # Cocotb test alone does not establish register-file characterization or
    # the independent served-fetch/store oracle.
    assert result.returncode == 0, result.stderr[-2000:]
    assert 'TESTS=1 PASS=1 FAIL=0' in result.stdout
    assert labels['simulation']['state'] == 'completed'
    assert labels['main_hdl'] == 'VHDL'
    analyses = [entry['argv'] for entry in invocations if '-a' in entry['argv']]
    assert [str(Path(argv[-1]).relative_to(source)) for argv in analyses] == authored['files']
    assert all('--std=08' in argv and '--work=work' in argv for argv in analyses)
    run = next(entry['argv'] for entry in invocations if '-r' in entry['argv'])
    assert '-gPIPELINED_WISHBONE=true' in run
    assert labels['analysis']['state'] == 'partial'
    assert labels['analysis']['reason'] == 'No visible register-file candidate was found'
    assert all(labels.get(key) is None for key in
               ('xlen', 'gpr_layout', 'datapath_organization', 'superscalar'))
