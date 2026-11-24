import os
import logging
import argparse
import sys
import re
import shlex

from pathlib import Path
from config import load_config

BASE_DIR = Path(__file__).resolve().parent.parent.parent
VERILATOR_VISIBILITY_FLAGS = "--public-flat-rw --trace --trace-structs --trace-underscore"
TRACE_UNDERSCORE_INCOMPATIBLE_CORES = {
    "cv32e40x",
}

VERILATOR_LANGUAGE_ALIASES = {
    '2005': '1364-2005',
    '2001': '1364-2001',
    '1995': '1364-1995',
}


def verilator_compile_args(config: dict, requires_timing: bool = False,
                           wrapper_top: bool = False) -> str:
    """Build arguments for mixed Verilog core and SystemVerilog wrapper sources."""
    language_version = str(config.get('language_version', '1800-2017'))
    language_version = VERILATOR_LANGUAGE_ALIASES.get(language_version, language_version)
    extra_flags = list(config.get('extra_flags') or [])

    # A few existing configs express the language as an explicit flag. Fold it
    # into the canonical argument so Verilator never receives two languages.
    filtered_flags = []
    index = 0
    while index < len(extra_flags):
        flag = str(extra_flags[index])
        if flag == '--language' and index + 1 < len(extra_flags):
            language_version = str(extra_flags[index + 1])
            index += 2
            continue
        if wrapper_top and flag.startswith('-G'):
            # -G targets Verilator's top module. The Processor CI wrapper has
            # no such parameters; its core instance owns any overrides.
            index += 1
            continue
        filtered_flags.append(flag)
        index += 1

    # The Processor CI wrapper and bridges are SystemVerilog. For legacy cores,
    # select Verilog only by .v extension instead of globally downgrading .sv.
    extension_language = []
    if language_version.startswith('1364-'):
        extension_language = [f'+{language_version}ext+.v']
        language_version = '1800-2017'

    visibility_flags = VERILATOR_VISIBILITY_FLAGS.split()
    core_name = config.get('name')
    if core_name in TRACE_UNDERSCORE_INCOMPATIBLE_CORES:
        visibility_flags.remove('--trace-underscore')
    if config.get('verilator_public_depth') is not None:
        # A shallow VPI core intentionally exposes only wrapper-level aliases.
        # Recursive structure/underscore tracing retains implementation state
        # despite that bound and corrupts some large Verilator models. Keep
        # basic tracing because Cocotb's Verilator harness links against it.
        visibility_flags = [
            flag for flag in visibility_flags
            if flag not in {'--trace-structs', '--trace-underscore'}
        ]

    args = [
        '--language', language_version, *extension_language, '-DSIMULATION', '-Wno-fatal',
        '-Wno-lint', *visibility_flags, *filtered_flags,
    ]
    if config.get('two_memory', config.get('two_memories', False)) and not any(
        flag in {'-DENABLE_SECOND_MEMORY', '+define+ENABLE_SECOND_MEMORY'}
        for flag in filtered_flags
    ):
        args.append('-DENABLE_SECOND_MEMORY')
    if requires_timing and '--timing' not in filtered_flags and '--no-timing' not in filtered_flags:
        args.append('--timing')
    return ' '.join(shlex.quote(arg) for arg in args)

def escape_spaces(path: str) -> str:
    return re.sub(r'(?<!\\) ', r'\\ ', path)


def write_verilog_include_dir(makefile, directory: str) -> None:
    """Preserve spaces through Cocotb's include-dir word splitting."""
    if ' ' in directory:
        makefile.write(f'COMPILE_ARGS += {shlex.quote("-I" + directory)}\n')
    else:
        makefile.write(f'VERILOG_INCLUDE_DIRS += {directory}\n')


def source_requires_timing(path: str) -> bool:
    """Detect active Verilog delay controls in a wrapper source."""
    try:
        text = Path(path).read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError):
        return False
    text = re.sub(r'/\*.*?\*/', '', text, flags=re.DOTALL)
    text = re.sub(r'//.*', '', text)
    # Parenthesized ``module #(...) instance`` parameter overrides are not
    # timing controls. Numeric ``#10`` delays are sufficient for the wrappers
    # currently supported and avoid that false positive.
    return re.search(r'(?<![\w$])#\s*\d', text) is not None


def resolve_internal_rtl_directory(top_folder: str) -> Path:
    """Locate the shared Processor CI protocol bridges for any wrapper set."""
    top_path = Path(top_folder)
    candidates = (
        top_path / 'internal',
        top_path.parent / 'wrappers_golden' / 'internal',
        BASE_DIR / 'RV-Bench' / 'wrappers_golden' / 'internal',
    )
    required = (
        'ahblite_to_wishbone.sv',
        'axi4lite_to_wishbone.sv',
        'axi4_to_wishbone.sv',
    )
    for candidate in candidates:
        if all((candidate / filename).is_file() for filename in required):
            return candidate
    raise FileNotFoundError(
        f"Could not locate shared Processor CI bridge RTL for wrapper folder {top_folder}"
    )


def _write_isolated_verilator_vpath(makefile) -> None:
    """Keep runtime sources visible without searching neighboring builds."""
    # Generated Vtop.mk files add parent/source directories to VPATH. A nested
    # build can then accept sim_build/verilator.o from a different processor,
    # even though it was compiled against an incompatible Vtop layout.
    # Command-line VPATH overrides those broad entries; retain only the actual
    # Verilator runtime sources and Cocotb's simulator harness.
    makefile.write(
        'PROCESSOR_CI_VERILATOR_ROOT = $(shell verilator -V | '
        "sed -n 's/^[[:space:]]*VERILATOR_ROOT[[:space:]]*=[[:space:]]*//p' | head -1)\n"
    )
    makefile.write(
        'PROCESSOR_CI_COCOTB_VERILATOR_DIR = '
        '$(shell cocotb-config --share)/lib/verilator\n'
    )
    makefile.write(
        'BUILD_ARGS += VPATH=$(PROCESSOR_CI_COCOTB_VERILATOR_DIR):'
        '$(PROCESSOR_CI_VERILATOR_ROOT)/include:'
        '$(PROCESSOR_CI_VERILATOR_ROOT)/include/vltstd\n'
    )


def standard_makefile(processor_name: str, language: str, config_folder: str, output_dir: str, makefile_path: str, core_directory: str, cocotb_name: str = 'cocotb_labeler'):

    config = load_config(config_folder, processor_name)

    # Load the processor configuration
    inc_dir = config['include_dirs']
    sim_files = config['files']
    top_module = config['top_module']
    language_version = config['language_version']

    # Write the Makefile content
    with open(makefile_path, 'a', encoding='utf-8') as makefile:
        if language == 'Verilog':
            # Icarus does not accept Verilator's -G top overrides. Named
            # RV-Bench presets use Verilator so their selected core parameters
            # reach the simulator; ordinary standalone Verilog keeps Icarus.
            if config.get('rvbench_verilog_top_params'):
                makefile.write('SIM ?= verilator\n')
                makefile.write('TOPLEVEL_LANG ?= verilog\n')
                makefile.write(f'COMPILE_ARGS ?= {verilator_compile_args(config)}\n')
            else:
                makefile.write('SIM ?= icarus\n')
                makefile.write('TOPLEVEL_LANG ?= verilog\n')
                makefile.write(f'COMPILE_ARGS ?= -g{language_version}\n')
            write_verilog_include_dir(makefile, core_directory)
            for dirs in inc_dir:
                write_verilog_include_dir(makefile, f'{core_directory}/{dirs}')
            for file in sim_files:
                path = escape_spaces(f'{core_directory}/{file}')
                makefile.write(f'VERILOG_SOURCES += {path}\n')
        elif language == 'SystemVerilog':
            makefile.write('SIM ?= verilator\n')
            makefile.write('TOPLEVEL_LANG ?= verilog\n')
            makefile.write(f'COMPILE_ARGS ?= {verilator_compile_args(config)}\n')
            write_verilog_include_dir(makefile, core_directory)
            for dirs in inc_dir:
                write_verilog_include_dir(makefile, f'{core_directory}/{dirs}')
            for file in sim_files:
                path = escape_spaces(f'{core_directory}/{file}')
                makefile.write(f'VERILOG_SOURCES += {path}\n')
        elif language == 'VHDL':
            makefile.write('SIM ?= verilator\n')
            makefile.write('TOPLEVEL_LANG ?= verilog\n')
            makefile.write(f'COMPILE_ARGS ?= --language 1800-2012 -Wno-fatal {VERILATOR_VISIBILITY_FLAGS}\n')
            vhdl_dir = Path(os.environ.get('RVB_SCRATCH_DIR', BASE_DIR / 'build')) / 'vhdl'
            makefile.write(f'VERILOG_SOURCES += {escape_spaces(str(vhdl_dir / f"{processor_name}.v"))}\n')
        makefile.write(f'TOPLEVEL = {top_module}\n')
        makefile.write(f'MODULE = {cocotb_name}\n')
        makefile.write(f'OUTPUT_DIR = {output_dir}/{processor_name}\n')
        makefile.write(f'SIM_BUILD = sim_build/{processor_name}\n')
        _write_isolated_verilator_vpath(makefile)
        makefile.write('export OUTPUT_DIR\n')
        makefile.write('include $(shell cocotb-config --makefiles)/Makefile.sim\n')

    return makefile_path



def processor_top_makefile(processor_name: str, language: str, config_folder: str, top_folder: str, output_dir: str, makefile_path: str, core_directory: str, ollama_flag: bool, cocotb_name: str = 'cocotb_labeler'):
    config = load_config(config_folder, processor_name)
    top_module = "processorci_top"
    inc_dir = config['include_dirs']
    sim_files = config['files']
    two_memories = bool(config.get('two_memory', config.get('two_memories', False))) or (
        str((config.get('interface') or {}).get('memory_interface', '')).lower() == 'dual'
    )
    native_vhdl = next(
        (Path(top_folder) / f'{stem}{extension}'
         for stem in (processor_name, f'{processor_name}_wrapper')
         for extension in ('.vhd', '.vhdl')
         if (Path(top_folder) / f'{stem}{extension}').is_file()),
        None,
    ) if language.lower() == 'vhdl' else None
    wrapper_path = str(native_vhdl or Path(top_folder) / f'{processor_name}.sv')
    if config.get('inspector_simulator') and not native_vhdl:
        raise ValueError('inspector_simulator requires a native VHDL wrapper')
    internal_rtl = None if native_vhdl else resolve_internal_rtl_directory(top_folder)
    verification_memory = None
    if not native_vhdl:
        # The shared bridges can live in RV-Bench's overlay, while the
        # signature program belongs to the pinned wrapper simulator.
        candidates = (
            BASE_DIR / 'wrappers' / 'internal' / 'memory.hex',
            internal_rtl / 'memory.hex',
        )
        verification_memory = next((path.resolve() for path in candidates if path.is_file()), None)
        if verification_memory is None:
            raise FileNotFoundError('Inspector verification memory not found in wrapper simulator or shared RTL')

    # Write the Makefile content
    with open(makefile_path, 'a', encoding='utf-8') as makefile:
        simulator = config.get('inspector_simulator', 'ghdl') if native_vhdl else 'verilator'
        if simulator == 'nvc':
            # NVC's VHPI exposes VHDL arrays that GHDL's VPI cannot expose.
            # A named configuration explicitly selects this backend; the
            # caller's SIM environment must not silently replace it.
            makefile.write('SIM = nvc\n')
        elif simulator == 'ghdl-ubuntu':
            # The Ubuntu host-package lock supplies a stable GHDL build. The
            # OSS CAD Suite GHDL can crash in its VPI startup for some cores.
            makefile.write('SIM = ghdl\n')
            makefile.write('GHDL_BIN_DIR = /usr/bin\n')
        else:
            makefile.write(f'SIM ?= {simulator}\n')
        makefile.write(f'TOPLEVEL_LANG ?= {"vhdl" if native_vhdl else "verilog"}\n')
        makefile.write(f'export TWO_MEMORIES = {two_memories}\n')
        makefile.write(f'export OLLAMA = {ollama_flag}\n')
        if verification_memory is not None:
            makefile.write(f'COCOTB_PLUSARGS += {shlex.quote(f"+MEMORY_HEX={verification_memory}")}\n')
        if native_vhdl:
            version = str(config.get('language_version') or '08')
            if version in {'2008', 'vhdl2008'}:
                version = '08'
            if simulator == 'nvc':
                nvc_standard = {
                    '87': '1987', '93': '1993', '93c': '1993',
                    '08': '2008', '19': '2019',
                }.get(version)
                if nvc_standard is None:
                    raise ValueError(f'unsupported NVC VHDL standard: {version}')
                makefile.write(f'EXTRA_ARGS = --std={nvc_standard}\n')
            flags = [str(flag) for flag in config.get('extra_flags', []) if flag != '--latches']
            makefile.write(f'GHDL_ARGS ?= {" ".join(shlex.quote(flag) for flag in [f"--std={version}", *flags])}\n')
            # Cocotb/GHDL supports VHDL_SOURCES_<library>. Keep the configured
            # library for each GRLIB source; the wrapper is analyzed into the
            # ordinary work library and resolves those units via library/use.
            tagged_libraries = any(isinstance(item, dict) and item.get('library') for item in sim_files)
            if simulator == 'nvc' and tagged_libraries:
                libraries = {
                    item['library'] for item in sim_files
                    if isinstance(item, dict) and item.get('library')
                }
                library_order = config.get('inspector_vhdl_lib_order')
                if (not isinstance(library_order, list)
                        or len(library_order) != len(libraries)
                        or set(library_order) != libraries):
                    raise ValueError(
                        'inspector_vhdl_lib_order must list each configured VHDL library once'
                    )
                makefile.write(f'VHDL_LIB_ORDER = {" ".join(library_order)}\n')
            wrapper_library = 'work' if tagged_libraries else config.get('work_library', 'work')
            makefile.write(f'RTL_LIBRARY ?= {wrapper_library}\n')
            for item in sim_files:
                file = item['file'] if isinstance(item, dict) else item
                library = item.get('library') if isinstance(item, dict) else None
                variable = f'VHDL_SOURCES_{library}' if library else 'VHDL_SOURCES'
                path = escape_spaces(f'{core_directory}/{file}')
                makefile.write(f'{variable} += {path}\n')
            makefile.write(f'VHDL_SOURCES += {escape_spaces(wrapper_path)}\n')
        elif language.lower() != 'vhdl':
            makefile.write(
                f'COMPILE_ARGS ?= {verilator_compile_args(config, source_requires_timing(wrapper_path), wrapper_top=True)}\n'
            )
            public_depth = config.get('verilator_public_depth')
            if public_depth is not None:
                public_depth = int(public_depth)
                if public_depth < 1:
                    raise ValueError('verilator_public_depth must be at least 1')
                # Cocotb appends --public-flat-rw after COMPILE_ARGS. EXTRA_ARGS
                # is the only later hook, so explicitly narrow VPI visibility
                # to wrapper-level ports for designs that expose stable aliases.
                makefile.write(
                    f'EXTRA_ARGS += --no-public-flat-rw --public-depth {public_depth}\n'
                )
            write_verilog_include_dir(makefile, core_directory)
            for dirs in inc_dir:
                write_verilog_include_dir(makefile, f'{core_directory}/{dirs}')
            for file in sim_files:
                path = escape_spaces(f'{core_directory}/{file}')
                makefile.write(f'VERILOG_SOURCES += {path}\n')
        else:
            makefile.write(f'COMPILE_ARGS ?= --language 1800-2012 -DSIMULATION -Wno-fatal -Wno-lint {VERILATOR_VISIBILITY_FLAGS}\n')
            # directory from where the script is being called
            vhdl_dir = Path(os.environ.get('RVB_SCRATCH_DIR', BASE_DIR / 'build')) / 'vhdl'
            makefile.write(f'VERILOG_SOURCES += {escape_spaces(str(vhdl_dir / f"{processor_name}.v"))}\n')
        if not native_vhdl:
            makefile.write(f'VERILOG_SOURCES += {escape_spaces(str(internal_rtl / "ahblite_to_wishbone.sv"))}\n')
            makefile.write(f'VERILOG_SOURCES += {escape_spaces(str(internal_rtl / "axi4lite_to_wishbone.sv"))}\n')
            makefile.write(f'VERILOG_SOURCES += {escape_spaces(str(internal_rtl / "axi4_to_wishbone.sv"))}\n')
            if processor_name == 'soft_riscv':
                makefile.write(f'VERILOG_SOURCES += {escape_spaces(str(internal_rtl / "memory.sv"))}\n')
            if processor_name == 'black-parrot':
                makefile.write(f'VERILOG_SOURCES += {escape_spaces(str(internal_rtl / "blackparrot_dma_to_wishbone.sv"))}\n')
            makefile.write(f'VERILOG_SOURCES += {escape_spaces(wrapper_path)}\n')
        makefile.write(f'TOPLEVEL = {top_module}\n')
        makefile.write(f'MODULE = {cocotb_name}\n')
        makefile.write(f'OUTPUT_DIR = {output_dir}/{processor_name}\n')
        makefile.write(f'SIM_BUILD = sim_build/{processor_name}\n')
        if not native_vhdl:
            _write_isolated_verilator_vpath(makefile)
        makefile.write('export OUTPUT_DIR\n')
        makefile.write('include $(shell cocotb-config --makefiles)/Makefile.sim\n') 

    return makefile_path


def create_cocotb_makefile(processor_name: str, language: str, config_folder: str, top_folder: str, output_dir: str, core_directory: str, ollama_flag: bool, cocotb_name: str = 'cocotb_labeler'):
    """Create a Makefile for cocotb simulation.

    Args:
        processor_name (str): Name of the processor.
        language (str): Programming language of the processor (e.g., 'verilog', 'systemverilog', 'vhdl').
        config_folder (str): Path to the configuration folder.
        top_folder (str): Path to folder containg all the top "shells".
        output_dir (str): Directory to save the generated Makefile.
        core_directory (str): Directory containing the processor source files (repository).
        cocotb_name (str): Name of the cocotb module. Defaults to 'cocotb_labeler'.
    """
    logging.basicConfig(
        level=logging.WARNING,
        format='%(levelname)s: %(message)s',
    )

    print(f"Creating Makefile for {processor_name}...")

    # Ensure the output folder exists
    os.makedirs(output_dir, exist_ok=True)

    processor_dir = os.path.join(output_dir, processor_name)
    # Ensure the processor directory exists
    os.makedirs(processor_dir, exist_ok=True)

    # Define the Makefile path
    makefile_path = os.path.join(processor_dir, f'{processor_name}.mk')

    # Check if the Makefile already exists
    if os.path.exists(makefile_path):
        os.remove(makefile_path)

    with open(makefile_path, 'w', encoding='utf-8') as makefile:
        makefile.write('# Makefile generated by create_cocotb_makefile.py\n')
        makefile.write('# Do not edit this file manually.\n')
        makefile.write('\n')

    # Check if the top folder exists
    if os.path.exists(top_folder):
        top_path = top_folder  # Keep relative path
        extensions = ('.vhd', '.vhdl', '.sv') if language.lower() == 'vhdl' else ('.sv',)
        top_file = next(
            (os.path.join(top_folder, f'{stem}{extension}')
             for stem in (processor_name, f'{processor_name}_wrapper')
             for extension in extensions
             if os.path.isfile(os.path.join(top_folder, f'{stem}{extension}'))),
            os.path.join(top_folder, f'{processor_name}{extensions[0]}'),
        )
    else:
        top_path = ""
        top_file = ""

    # Check if there is a top file for the processor
    if not os.path.exists(top_file):
        logging.warning(f'Top file {top_file} does not exist. Simulating without processor_ci top file.')
        makefile_path = standard_makefile(
            processor_name, 
            language, 
            config_folder, 
            output_dir, 
            makefile_path, 
            core_directory,
            cocotb_name
        )
    else:
        makefile_path = processor_top_makefile(
            processor_name,
            language,
            config_folder, 
            top_path, 
            output_dir, 
            makefile_path, 
            core_directory,
            ollama_flag,
            cocotb_name
        )

    return makefile_path


def main(processor_name: str, config_folder: str, output_dir: str, ollama_flag: bool, cocotb_name: str):
    """Main function to create the cocotb Makefile.

    Args:
        processor_name (str): Name of the processor.
        config_folder (str): Path to the configuration file.
        output_dir (str): Directory to save the generated Makefile.
        cocotb_name (str): Name of the cocotb module.
    """
    makefile_path = create_cocotb_makefile(processor_name, config_folder, output_dir, ollama_flag, cocotb_name)
    logging.info(f'Makefile created at: {makefile_path}')
    return makefile_path


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Create a cocotb Makefile for simulation.')
    parser.add_argument(
        '-n', 
        '--name',
        type=str,
        required=True,
        help='Name of the processor.'
    )
    parser.add_argument(
        '-c',
        '--config',
        type=str,
        required=True,
        help='Path to the configuration folder.'
    )    
    parser.add_argument(
        '-o',
        '--output',
        type=str,
        required=True,
        help='Directory to save the generated Makefile.'
    )
    parser.add_argument(
        '-l',
        '--cocotb_name',
        type=str,
        default='cocotb_labeler',
        help='Name of the cocotb module. Defaults to "cocotb_labeler".'
    )
    parser.add_argument(
        '--ollama_flag',
        type=str,
        default=False,
        help='Ollama flag for the Makefile.'
    )
    args = parser.parse_args()
    processor_name = args.name
    config_folder = args.config
    output_dir = args.output
    cocotb_name = args.cocotb_name
    ollama_flag = args.ollama_flag
    main(processor_name, config_folder, output_dir, ollama_flag, cocotb_name)
    
