"""Opt-in pinned F03x NORMAL neutral CLI boundary observation."""

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest


BENCH = Path('/home/gabcro/Code/Processor_CI/RV-Bench')
HANDOFF = Path('/home/gabcro/orca/workspaces/processor_ci_wrapper/wrapper-foundation/docs/f03x-ack-response-2026-12-10.json')
ORACLE = Path(__file__).parent / 'fixtures/f03x_hdl3c_oracle.json'
MAIN = Path(__file__).resolve().parents[1] / 'src/main.py'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_f03x_normal_neutral_cli_boundary(tmp_path):
    if os.environ.get('RUN_F03X_NEUTRAL_CLI') != '1':
        pytest.skip('set RUN_F03X_NEUTRAL_CLI=1 for the one bounded normal CLI attempt')

    handoff = json.loads(HANDOFF.read_text())
    pins = handoff['pins']
    oracle = json.loads(ORACLE.read_text())
    config = BENCH / 'config/cores/F03x.json'
    patch = BENCH / 'overlay/_repos/F03x/patches/F03x.patch'
    checked = Path('/tmp/f03x-checked-binding-job-5fcc456e/output/F03x.vhd')
    overlay = BENCH / 'overlay/F03x/wrappers/F03x.vhd'
    image = Path(oracle['image_path'])
    original = BENCH / 'cores/F03x'
    assert subprocess.check_output(['git', '-C', str(original), 'rev-parse', 'HEAD'], text=True).strip() == pins['source_revision'] == oracle['source_revision']
    for path, expected in ((config, pins['config_sha256']), (patch, pins['patch_sha256']),
                           (checked, pins['overlay_sha256']), (overlay, pins['overlay_sha256']),
                           (image, oracle['image_sha256'])):
        assert sha(path) == expected, f'pin mismatch: {path}'
    authored = json.loads(config.read_text())
    assert authored['files'] == pins['selected_files']
    assert authored['inspector_simulator'] == 'nvc'
    assert authored['extra_flags'] == ['-frelaxed', '-Wno-hide', '-fsynopsys', '--latches']
    assert authored['simulation_extra_flags'] == ['-DPIPELINED_WISHBONE']
    for name, digest in pins['selected_source_sha256'].items():
        assert sha(original / name) == digest
    assert [int(line.strip(), 16) for line in image.read_text().splitlines() if line.strip()] == [int(row['word'], 16) for row in oracle['words']]

    prepared = tmp_path / 'prepared'
    source = prepared / 'F03x'
    shutil.copytree(original, source, ignore=shutil.ignore_patterns('.git'))
    subprocess.run(['patch', '-p1', '-i', str(patch)], cwd=source,
                   text=True, capture_output=True, timeout=10, check=True)
    for name, digest in handoff['private_patched_source_sha256'].items():
        assert sha(source / name) == digest
    wrappers = tmp_path / 'wrappers'
    wrappers.mkdir()
    shutil.copy2(checked, wrappers / 'F03x.vhd')
    assert sha(wrappers / 'F03x.vhd') == pins['overlay_sha256']

    # The catalog's vhdl_generic value is explicit. The existing Inspector
    # route rejects this wrapper-local control because it is not forwarded to
    # the core. This prevents a build of the wrapper's false default.
    document = {
        'kind': 'core-config', 'schema_version': '1.1.0',
        'config_key': 'F03x', 'name': 'F03x', 'folder': 'F03x',
        'repository': authored['repository'], 'source_revision': pins['source_revision'],
        'source_sets': {'files': [{'file': name, 'library': 'work'} for name in authored['files']]},
        'elaboration': {'top': authored['top_module']},
        'tool_options': {'simulation': {'flags': {'ghdl':
            ['--std=08', '-frelaxed', '-Wno-hide', '-fsynopsys']}}},
        'design': {'family': 'F03x', 'selected_values': {'PIPELINED_WISHBONE': True}},
    }
    catalog = {'parameters': [{'name': 'PIPELINED_WISHBONE', 'type': 'bool',
                'application': {'kind': 'vhdl_generic', 'target': 'PIPELINED_WISHBONE'}}]}
    config_path = tmp_path / 'F03x.json'
    catalog_path = tmp_path / 'catalog.json'
    config_path.write_text(json.dumps(document, indent=2) + '\n')
    catalog_path.write_text(json.dumps(catalog, indent=2) + '\n')
    output = tmp_path / 'output'
    argv = [sys.executable, str(MAIN), '--input-format', 'neutral',
            '--single-processor', 'F03x', '--dir', str(prepared),
            '--config', str(config_path), '--output', str(output),
            '--top', str(wrappers), '--frontend', 'ghdl',
            '--source-revision', pins['source_revision'], '--catalog', str(catalog_path),
            '--core-timeout', '180', '--core-idle-timeout', '180']
    (tmp_path / 'cli_argv.json').write_text(json.dumps(argv, indent=2) + '\n')
    env = {**os.environ, 'PATH': str(Path(sys.executable).parent) + os.pathsep + os.environ['PATH'],
           'PYTHONDONTWRITEBYTECODE': '1',
           'PYTHONPATH': '/home/gabcro/Code/Processor_CI/processor_ci_configuration_contracts/src'}
    try:
        result = subprocess.run(argv, cwd=tmp_path, env=env, text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                timeout=180, check=False)
    except subprocess.TimeoutExpired as exc:
        (tmp_path / 'cli.log').write_bytes(exc.stdout or b'')
        pytest.fail(f'normal CLI external wall timeout; artifacts={tmp_path}')
    (tmp_path / 'cli.log').write_text(result.stdout)
    report = output / 'F03x/F03x_labels.json'
    assert report.is_file(), f'missing static report; artifacts={tmp_path}; output={result.stdout[-2000:]}'
    labels = json.loads(report.read_text())['F03x']
    assert result.returncode == 1, result.stdout
    assert 'does not directly forward selected VHDL generic' in result.stdout, result.stdout
    assert labels['main_hdl'] == 'VHDL'
    assert labels['hdl_evidence']['paths'] == ['klessydra-f0-3th/STR-Klessydra_top.vhd']
    assert labels['main_license'] is None and labels['license_status'] == 'undetected'
    assert labels['simulation']['state'] == 'failed'
    assert labels['simulation']['phase'] == 'build_plan'
    assert labels['simulation']['frontend_invocations'] == []
    assert not list(tmp_path.rglob('frontend_argv.jsonl'))
    assert not list(tmp_path.rglob('Makefile'))
