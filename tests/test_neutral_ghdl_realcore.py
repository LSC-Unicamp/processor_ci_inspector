"""Pinned riscv-hls neutral projection and wrapper preflight.

The native simulator observations for this pin are documented in
``docs/hdl_discovery_checkpoint.md``. This test does not run a real-core
simulation, so its success does not claim a completed bus transaction.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from cocotb_makefile_creator import _neutral_wrapper
from neutral_input import load_inspector_inputs

BENCH_REVISION = 'bc479527debe00bee704f16a86b2ae739114adad'
CORE_REVISION = 'c2d40eb8ff6899b70f81cbb67690039c932a2c42'
FILES = [
    f'riscv-core/vivado/nexys4-ddr/nexys4-ddr.srcs/sources_1/bd/toplevel/ipshared/f547/hdl/vhdl/{name}.vhd'
    for name in ('cpu_step_csr', 'cpu_step', 'write_reg')
]
FLAGS = ['--std=08', '-fsynopsys', '-frelaxed']


def test_pinned_riscv_hls_projection_and_wrapper(tmp_path):
    bench = Path(os.environ.get('RVB_REPO', '/home/gabcro/Code/Processor_CI/RV-Bench'))
    core = bench / 'cores/riscv-hls'
    legacy_path = bench / 'config/cores/riscv-hls.json'
    wrapper = bench / 'overlay/riscv-hls/wrappers/riscv-hls.vhd'
    if not (legacy_path.is_file() and wrapper.is_file() and core.is_dir()):
        pytest.skip('prepared RV-Bench riscv-hls checkout is unavailable')
    assert subprocess.check_output(['git', '-C', str(bench), 'rev-parse', 'HEAD'], text=True).strip() == BENCH_REVISION
    assert subprocess.check_output(['git', '-C', str(core), 'rev-parse', 'HEAD'], text=True).strip() == CORE_REVISION
    legacy = json.loads(legacy_path.read_text(encoding='utf-8'))
    assert legacy['files'] == FILES
    assert legacy['top_module'] == 'cpu_step'
    assert legacy['language_version'] == '08'
    assert legacy['extra_flags'] == FLAGS[1:]
    assert legacy['inspector_simulator'] == 'ghdl-ubuntu'
    assert all((core / name).is_file() for name in FILES)

    document = {
        'kind': 'core-config', 'schema_version': '1.1.0',
        'config_key': 'riscv-hls', 'name': legacy['name'],
        'folder': legacy['folder'], 'repository': legacy['repository'],
        'source_revision': CORE_REVISION,
        'source_sets': {'files': legacy['files']},
        'elaboration': {'top': legacy['top_module']},
        'tool_options': {'simulation': {'flags': {'ghdl': FLAGS}}},
    }
    config = tmp_path / 'riscv-hls.json'
    config.write_text(json.dumps(document), encoding='utf-8')
    inputs = load_inspector_inputs(
        config, source_root=core, source_revision=CORE_REVISION,
        frontend='ghdl', frontend_version='6.0.0',
        defaults={'timeout_seconds': 120},
    )
    assert inputs.simulation_sources == FILES
    assert inputs.raw['tool_options']['flags'] == FLAGS
    assert inputs.raw['vhdl_libraries'] == dict.fromkeys(FILES, 'work')
    selected = tmp_path / 'wrappers'
    selected.mkdir()
    (selected / wrapper.name).symlink_to(wrapper)
    assert _neutral_wrapper(selected, 'riscv-hls', 'cpu_step', 'ghdl').resolve() == wrapper
    # This pinned overlay assigns the ACK mux but never reads it in bus or
    # core control logic. A request drop cannot establish an ACK handshake.
    ack_references = [line.strip() for line in wrapper.read_text(encoding='utf-8').splitlines()
                      if 'core_ack_mux' in line]
    assert len(ack_references) == 4
    assert all('<= ' in line for line in ack_references[1:])
