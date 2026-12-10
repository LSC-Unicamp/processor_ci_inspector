#!/usr/bin/env python3

import sys
import json
import os
import subprocess
from pathlib import Path

# Diretórios principais
BASE_DIR = Path(__file__).resolve().parent.parent
RTL_DIR = BASE_DIR / 'rtl'
CONFIG_DIR = BASE_DIR / 'config'
INTERNAL_DIR = BASE_DIR / 'internal'
BUILD_DIR = Path(os.environ.get('RVB_SCRATCH_DIR', BASE_DIR / 'build')) / 'vhdl'
PROCESSADOR_BASE = Path('/eda/processadores')


def main():
    if len(sys.argv) != 2:
        print('Uso: simulate.py <nome_do_processador>')
        sys.exit(1)

    cpu_name = sys.argv[1]

    print('[INFO] Iniciando simulação do processador:', cpu_name)

    config_file = CONFIG_DIR / f'{cpu_name}.json'
    top_module_file = RTL_DIR / f'{cpu_name}.sv'

    if not config_file.exists():
        print(f'[ERRO] Configuração não encontrada: {config_file}')
        sys.exit(1)

    if not top_module_file.exists():
        print(f'[ERRO] Top module não encontrado: {top_module_file}')
        sys.exit(1)

    with open(config_file) as f:
        config = json.load(f)

    file_list = config.get('files', [])
    include_dirs = config.get('include_dirs', [])
    other_files = []

    for file_rel in file_list:
        file_rel = file_rel['file'] if isinstance(file_rel, dict) else file_rel
        src_file = PROCESSADOR_BASE / cpu_name / file_rel
        if src_file.suffix.lower() in ('.vhdl', '.vhd'):
            raise ValueError(
                f'{src_file} is VHDL; native VHDL simulation requires a processorci_top wrapper'
            )
        if not src_file.exists():
            print(f'[AVISO] Arquivo não encontrado: {src_file}')
            continue
        other_files.append(str(src_file))

    other_files.append(str(top_module_file))
    other_files += [
        str(INTERNAL_DIR / 'verification_top.sv'),
        str(INTERNAL_DIR / 'memory.sv'),
        str(INTERNAL_DIR / 'axi4_to_wishbone.sv'),
        str(INTERNAL_DIR / 'axi4lite_to_wishbone.sv'),
        str(INTERNAL_DIR / 'ahblite_to_wishbone.sv'),
    ]

    include_flags = []
    for inc_dir in include_dirs:
        inc_path = PROCESSADOR_BASE / cpu_name / inc_dir
        if inc_path.exists():
            include_flags.append(f'-I{inc_path}')
        else:
            print(f'[AVISO] Diretório de include não encontrado: {inc_path}')

    verilator_cmd = [
        'verilator',
        '--cc',
        '--exe',
        '--build',
        '--trace',
        '-Wno-fatal',
        '-DSIMULATION',
        '-DSYNTHESIS',
        '-DSYNTH',
        '-DEN_EXCEPT',
        '-DEN_RVZICSR',
        '-Wall',
        '-Wno-UNOPTFLAT',
        '-Wno-IMPLICIT',
        '-Wno-TIMESCALEMOD',
        '-Wno-UNUSED',
        '--top-module',
        'verification_top',
        str(INTERNAL_DIR / 'soc_main.cpp'),
        *other_files,
        *include_flags,
        '-CFLAGS',
        '-std=c++17',
    ]

    print(f"[CMD] {' '.join(verilator_cmd)}")
    subprocess.run(verilator_cmd, check=True, cwd=BUILD_DIR)

    sim_executable = BUILD_DIR / 'obj_dir' / 'Vverification_top'
    if sim_executable.exists():
        print('[INFO] Executando simulação...')
        subprocess.run([str(sim_executable)], check=True)
    else:
        print('[ERRO] Executável de simulação não encontrado.')


if __name__ == '__main__':
    main()
