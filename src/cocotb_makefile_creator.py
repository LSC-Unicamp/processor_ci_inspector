import hashlib
import os
import logging
import argparse
import sys
import re
import shlex

from pathlib import Path
from typing import TYPE_CHECKING

if __package__ == "src":
    from ._legacy_aliases import enable as _enable_legacy_imports
else:
    from _legacy_aliases import enable as _enable_legacy_imports

_enable_legacy_imports()

from config import load_config

if TYPE_CHECKING:
    from neutral_input import InspectorInputs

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

PROCESSOR_CI_BRIDGES = (
    'ahblite_to_wishbone.sv',
    'axi4lite_to_wishbone.sv',
    'axi4_to_wishbone.sv',
)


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
    text = _without_verilog_comments(text)
    # Parenthesized ``module #(...) instance`` parameter overrides are not
    # timing controls. Numeric ``#10`` delays are sufficient for the wrappers
    # currently supported and avoid that false positive.
    return re.search(r'(?<![\w$])#\s*\d', text) is not None


def _without_verilog_comments(text: str) -> str:
    return re.sub(r'/\*.*?\*/|//[^\n]*', ' ', text, flags=re.DOTALL)


def resolve_internal_rtl_directory(top_folder: str) -> Path:
    """Locate the shared Processor CI protocol bridges for any wrapper set."""
    top_path = Path(top_folder)
    candidates = (
        top_path / 'internal',
        top_path.parent / 'wrappers_golden' / 'internal',
        BASE_DIR / 'RV-Bench' / 'wrappers_golden' / 'internal',
    )
    for candidate in candidates:
        if all((candidate / filename).is_file() for filename in PROCESSOR_CI_BRIDGES):
            return candidate
    raise FileNotFoundError(
        f"Could not locate shared Processor CI bridge RTL for wrapper folder {top_folder}"
    )


def _verification_memory(internal_rtl: Path) -> Path:
    # The bridges can live in RV-Bench's overlay. The signature program
    # belongs to the pinned wrapper simulator.
    candidates = (
        BASE_DIR / 'wrappers' / 'internal' / 'memory.hex',
        internal_rtl / 'memory.hex',
    )
    for path in candidates:
        if path.is_file():
            return path.resolve()
    raise FileNotFoundError('Inspector verification memory not found in wrapper simulator or shared RTL')


def _processor_ci_bridges(internal_rtl: Path, processor_name: str) -> list[Path]:
    bridges = list(PROCESSOR_CI_BRIDGES)
    if processor_name == 'soft_riscv':
        bridges.append('memory.sv')
    if processor_name == 'black-parrot':
        bridges.append('blackparrot_dma_to_wishbone.sv')
    return [internal_rtl / name for name in bridges]


def _write_isolated_verilator_vpath(makefile, frontend: str = 'verilator') -> None:
    """Keep runtime sources visible without searching neighboring builds."""
    # Generated Vtop.mk files add parent/source directories to VPATH. A nested
    # build can then accept sim_build/verilator.o from a different processor,
    # even though it was compiled against an incompatible Vtop layout.
    # Command-line VPATH overrides those broad entries; retain only the actual
    # Verilator runtime sources and Cocotb's simulator harness.
    makefile.write(
        f'PROCESSOR_CI_VERILATOR_ROOT = $(shell {frontend} -V | '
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


def standard_makefile(processor_name: str, language: str, config_folder: str, output_dir: str, makefile_path: str, core_directory: str, cocotb_name: str = 'cocotb_labeler', *, resolved_config: dict | None = None):

    config = load_config(config_folder, processor_name) if resolved_config is None else resolved_config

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
        elif language.lower() == 'vhdl':
            raise ValueError(f'native VHDL wrapper is required for {processor_name}')
        makefile.write(f'TOPLEVEL = {top_module}\n')
        makefile.write(f'MODULE = {cocotb_name}\n')
        makefile.write(f'OUTPUT_DIR = {output_dir}/{processor_name}\n')
        makefile.write(f'SIM_BUILD = sim_build/{processor_name}\n')
        _write_isolated_verilator_vpath(makefile)
        makefile.write('export OUTPUT_DIR\n')
        makefile.write('include $(shell cocotb-config --makefiles)/Makefile.sim\n')

    return makefile_path



def processor_top_makefile(processor_name: str, language: str, config_folder: str, top_folder: str, output_dir: str, makefile_path: str, core_directory: str, ollama_flag: bool, cocotb_name: str = 'cocotb_labeler', *, resolved_config: dict | None = None):
    config = load_config(config_folder, processor_name) if resolved_config is None else resolved_config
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
    if language.lower() == 'vhdl' and native_vhdl is None:
        raise ValueError(f'native VHDL wrapper is required for {processor_name}')
    wrapper_path = str(native_vhdl or Path(top_folder) / f'{processor_name}.sv')
    if config.get('inspector_simulator') and not native_vhdl:
        raise ValueError('inspector_simulator requires a native VHDL wrapper')
    if native_vhdl and config.get('inspector_simulator') not in (None, 'ghdl', 'ghdl-ubuntu', 'nvc'):
        raise ValueError(f"unsupported Inspector simulator: {config['inspector_simulator']}")
    simulator = config.get('inspector_simulator', 'ghdl') if native_vhdl else 'verilator'
    generics = config.get('rvbench_vhdl_generics') or {}
    if generics and simulator == 'nvc':
        raise ValueError('selected legacy VHDL generics are unsupported with NVC')
    generic_args = (_neutral_ghdl_generic_args(native_vhdl, config['top_module'], generics)
                    if native_vhdl and generics else [])
    internal_rtl = None if native_vhdl else resolve_internal_rtl_directory(top_folder)
    verification_memory = _verification_memory(internal_rtl) if internal_rtl is not None else None

    # Write the Makefile content
    with open(makefile_path, 'a', encoding='utf-8') as makefile:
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
            if generic_args:
                makefile.write(f'override SIM_ARGS += {_neutral_make_args(generic_args)}\n')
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
        if not native_vhdl:
            for bridge in _processor_ci_bridges(internal_rtl, processor_name):
                makefile.write(f'VERILOG_SOURCES += {escape_spaces(str(bridge))}\n')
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


def create_cocotb_makefile(processor_name: str, language: str, config_folder: str, top_folder: str, output_dir: str, core_directory: str, ollama_flag: bool, cocotb_name: str = 'cocotb_labeler', *, resolved_config: dict | None = None):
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

    if language.lower() == 'vhdl' and not any(
        (Path(top_folder) / f'{stem}{extension}').is_file()
        for stem in (processor_name, f'{processor_name}_wrapper')
        for extension in ('.vhd', '.vhdl')
    ):
        raise ValueError(f'native VHDL wrapper is required for {processor_name}')

    # Check if there is a top file for the processor
    config_argument = {'resolved_config': resolved_config} if resolved_config is not None else {}
    if not os.path.exists(top_file):
        logging.warning(f'Top file {top_file} does not exist. Simulating without processor_ci top file.')
        makefile_path = standard_makefile(
            processor_name, 
            language, 
            config_folder, 
            output_dir, 
            makefile_path, 
            core_directory,
            cocotb_name,
            **config_argument,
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
            cocotb_name,
            **config_argument,
        )

    return makefile_path


# --trace-fst is an exact compile-time token selected through the neutral
# tool_options.simulation.flags route; value-carrying or prefixed variants
# remain unsupported and fail closed.
_VERILATOR_STAGE_FLAGS = {
    '--assert', '--no-assert', '--timing', '--no-timing', '--trace',
    '--trace-fst', '--trace-structs', '--trace-underscore',
    '-Wall', '-Wno-fatal', '-Wno-lint',
}
_GHDL_STAGE_FLAGS = {
    '-fexplicit', '-fsynopsys', '-frelaxed', '-frelaxed-rules',
    '--ieee=standard', '--ieee=synopsys', '--ieee=mentor', '--ieee=none',
}
_VERILATOR_STANDARD = r'(?:1364-(?:1995|2001|2005)|1800-(?:2005|2009|2012|2017|2023))'
_HDL_EXTENSIONS = {'.v': 'verilog', '.sv': 'systemverilog', '.vhd': 'vhdl', '.vhdl': 'vhdl'}


def _neutral_stage_standard(frontend: str, flags: list[str]) -> str | None:
    """Validate options expressible without changing Cocotb's build boundary."""
    standard = None
    tokens = iter(flags)
    for flag in tokens:
        if frontend == 'verilator':
            if flag in _VERILATOR_STAGE_FLAGS or re.fullmatch(r'-W(?:no-|error-)?[A-Z][A-Z0-9_-]*', flag):
                continue
            if flag != '--language':
                raise ValueError(f'unsupported neutral verilator simulation flag: {flag!r}')
            value = next(tokens, '')
            valid_standard = re.fullmatch(_VERILATOR_STANDARD, value)
        elif frontend == 'nvc':
            if flag == '--relaxed':
                continue
            if not flag.startswith('--std='):
                raise ValueError(f'unsupported neutral nvc simulation flag: {flag!r}')
            value = flag.removeprefix('--std=')
            valid_standard = re.fullmatch(r'1993|2000|2002|2008|2019', value)
        else:
            if flag in _GHDL_STAGE_FLAGS or re.fullmatch(r'-W(?:no-)?[a-z][a-z0-9-]*', flag):
                continue
            if not flag.startswith('--std='):
                raise ValueError(f'unsupported neutral ghdl simulation flag: {flag!r}')
            value = flag.removeprefix('--std=')
            valid_standard = re.fullmatch(r'87|93|93c|00|02|08|19', value)
        if not valid_standard or standard is not None:
            raise ValueError(f'invalid or repeated neutral {frontend} language standard: {value!r}')
        standard = value
    return standard


def _neutral_wrapper(folder: Path, key: str, top: str, frontend: str) -> Path:
    extensions = ('.sv',) if frontend == 'verilator' else ('.vhd', '.vhdl')
    wrapper = next((folder / f'{stem}{extension}'
                    for stem in (key, f'{key}_wrapper') for extension in extensions
                    if (folder / f'{stem}{extension}').is_file()), None)
    if wrapper is None:
        raise FileNotFoundError(f'neutral {frontend} job requires a processorci_top wrapper for {key}')
    source = wrapper.read_text(encoding='utf-8')
    core = re.escape(top)
    if frontend == 'verilator':
        source = _without_verilog_comments(source)
        body = re.search(r'\bmodule\s+processorci_top\b(.*?)\bendmodule\b', source, re.DOTALL)
        instance = rf'(?<![\w$]){core}(?:\s+[\w$]+\s*\(|\s*#\s*\()'
        compatible = body and re.search(instance, body[1])
    else:
        source = re.sub(r'--[^\n]*', ' ', source)
        entity = re.search(r'\bentity\s+processorci_top\s+is\b', source, re.IGNORECASE)
        body = re.search(r'\barchitecture\s+\w+\s+of\s+processorci_top\s+is\b(.*)',
                         source, re.IGNORECASE | re.DOTALL)
        instance = rf':\s*(?:entity\s+work\s*\.\s*|component\s+)?{core}\b'
        compatible = entity and body and re.search(instance, body[1], re.IGNORECASE)
    if not compatible:
        raise ValueError(f'wrapper {wrapper} must instantiate resolved core top {top!r} in processorci_top')
    return wrapper


def _neutral_ghdl_generic_args(wrapper: Path, top: str, generics: dict[str, str]) -> list[str]:
    """Accept only explicit wrapper generics forwarded unchanged to the core."""
    if not generics:
        return []
    source = re.sub(r'--[^\n]*', ' ', wrapper.read_text(encoding='utf-8'))
    entity = re.search(r'\bentity\s+processorci_top\s+is\b(.*?)\bend\b', source,
                       re.IGNORECASE | re.DOTALL)
    declarations = (re.search(r'\bgeneric\s*\(([^()]*)\)\s*;', entity[1],
                              re.IGNORECASE | re.DOTALL) if entity else None)
    core_instance = (rf':\s*(?:entity\s+work\s*\.\s*|component\s+)?'
                     rf'{re.escape(top)}\b')
    instances = re.findall(core_instance, source, re.IGNORECASE)
    instance = re.search(
        core_instance + r'\s+generic\s+map\s*\(([^()]*)\)',
        source, re.IGNORECASE | re.DOTALL,
    )
    declared = set()
    if declarations:
        for declaration in declarations[1].split(';'):
            match = re.fullmatch(r'\s*([A-Za-z_][A-Za-z0-9_]*)\s*:\s*[^;]+\s*', declaration)
            if match:
                declared.add(match[1].lower())
    forwarded = set()
    if instance:
        for association in instance[1].split(','):
            match = re.fullmatch(
                r'\s*([A-Za-z_][A-Za-z0-9_]*)\s*=>\s*([A-Za-z_][A-Za-z0-9_]*)\s*',
                association,
            )
            if match and match[1].lower() == match[2].lower():
                forwarded.add(match[1].lower())
    arguments = []
    selected = set()
    for name, value in generics.items():
        if (not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', name)
                or name.lower() in selected or len(instances) != 1
                or name.lower() not in declared or name.lower() not in forwarded):
            raise ValueError(
                f'wrapper {wrapper} does not directly forward selected VHDL generic '
                f'{name!r} to {top!r}'
            )
        selected.add(name.lower())
        arguments.append(f'-g{name}={value}')
    return arguments


def _neutral_wrapper_local_generic_args(wrapper: Path, generics: dict[str, bool | int]) -> tuple[list[str], str]:
    """Check typed selections against the selected wrapper entity's bytes."""
    source_bytes = wrapper.read_bytes()
    source = re.sub(r'--[^\n]*', ' ', source_bytes.decode('utf-8'))
    entities = re.findall(r'\bentity\s+processorci_top\s+is\b(.*?)\bend\s*(?:entity\b|processorci_top\b|;)',
                          source, re.IGNORECASE | re.DOTALL)
    if len(entities) != 1:
        raise ValueError(f'wrapper {wrapper} must declare exactly one processorci_top entity')
    clauses = re.findall(r'\bgeneric\s*\(([^()]*)\)\s*;', entities[0],
                         re.IGNORECASE | re.DOTALL)
    if len(clauses) != 1:
        raise ValueError(f'wrapper {wrapper} must declare one processorci_top generic clause')
    declared: dict[str, str] = {}
    duplicates: set[str] = set()
    for declaration in clauses[0].split(';'):
        match = re.fullmatch(
            r'\s*([A-Za-z_][A-Za-z0-9_]*(?:\s*,\s*[A-Za-z_][A-Za-z0-9_]*)*)'
            r'\s*:\s*(?:in\s+)?([A-Za-z_][A-Za-z0-9_]*)\b[^;]*',
            declaration, re.IGNORECASE | re.DOTALL,
        )
        if match:
            for name in re.split(r'\s*,\s*', match[1]):
                key = name.lower()
                if key in declared:
                    duplicates.add(key)
                declared[key] = match[2].lower()
    arguments = []
    selected = set()
    for name, value in generics.items():
        key = name.lower()
        expected = 'boolean' if type(value) is bool else 'integer' if type(value) is int else None
        if (not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', name)
                or key in selected or key in duplicates or declared.get(key) != expected):
            raise ValueError(f'wrapper {wrapper} lacks one matching typed declaration for '
                             f'selected VHDL generic {name!r}')
        selected.add(key)
        arguments.append(f'-g{name}={str(value).lower() if type(value) is bool else value}')
    return arguments, hashlib.sha256(source_bytes).hexdigest()


def _neutral_verilator_languages(sources: list[tuple[Path, str]], standard: str | None) -> list[str]:
    extension_languages: dict[str, str] = {}
    for path, language in sources:
        extension = path.suffix
        if not re.fullmatch(r'\.[A-Za-z0-9_]+', extension):
            raise ValueError(f'unsupported neutral Verilator source suffix: {path}')
        if extension_languages.setdefault(extension, language) != language:
            raise ValueError(f'cannot preserve per-file Verilator language for {path}: '
                             'each suffix must select one language')
    verilog = standard if standard and standard.startswith('1364-') else '1364-2005'
    systemverilog = standard if standard and standard.startswith('1800-') else '1800-2017'
    versions = {'verilog': verilog, 'systemverilog': systemverilog}
    return [f'+{versions[language]}ext+{extension}'
            for extension, language in extension_languages.items()]


def _neutral_make_value(value: str) -> str:
    if any(character in value for character in '\r\n\0'):
        raise ValueError('neutral Makefile values cannot contain line breaks or NUL')
    return value.replace('$', '$$').replace('#', '$(PROCESSOR_CI_HASH)')


def _neutral_make_args(values: list[str]) -> str:
    return ' '.join(_neutral_make_value(shlex.quote(value)) for value in values)


def _neutral_make_source(path: Path) -> str:
    # Cocotb reuses this list both as make prerequisites and as shell words.
    if not re.fullmatch(r'[a-zA-Z0-9_./ +\-]+', str(path)):
        raise ValueError(f'source path is unsupported by the neutral Cocotb Makefile: {path}')
    return escape_spaces(str(path))


def create_neutral_cocotb_makefile(
    inputs: 'InspectorInputs', top_folder: str, output_dir: str, core_directory: str,
    ollama_flag: bool, *, frontend_path: str | Path, cocotb_name: str = 'cocotb_labeler',
    makefile_path: str | Path | None = None,
) -> str:
    """Build the resolved simulation inputs with an existing Inspector wrapper."""
    job = inputs.raw
    frontend = job['frontend']
    if job['stage'] != 'simulation' or job['consumer'] != 'inspector':
        raise ValueError('neutral Makefile requires an Inspector simulation job')
    if frontend not in {'verilator', 'ghdl', 'nvc'}:
        raise ValueError(f'unsupported neutral Inspector frontend: {frontend}')
    if any(job['design'][field] for field in ('verilog_params', 'generator_inputs')):
        raise ValueError('neutral Inspector wrappers do not support Verilog parameters or generator inputs')
    if frontend == 'verilator' and job['design']['vhdl_generics']:
        raise ValueError('neutral Inspector VHDL generics require a VHDL frontend')
    wrapper_generics = job.get('integration_wrapper_vhdl_generics') or {}
    if frontend == 'verilator' and wrapper_generics:
        raise ValueError('neutral Inspector wrapper VHDL generics require a VHDL frontend')
    if job.get('integration_bindings'):
        raise ValueError('neutral Inspector wrappers do not support integration bindings')
    key, top = job['config_key'], job['top']
    if not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]*', key):
        raise ValueError(f'unsupported neutral Inspector config key: {key!r}')
    if not re.fullmatch(r'[a-zA-Z_][a-zA-Z0-9_$]*', top) or top.lower() == 'processorci_top':
        raise ValueError(f'unsupported neutral Inspector core top: {top!r}')
    if not re.fullmatch(r'\w+(?:\.\w+)*', cocotb_name, re.ASCII):
        raise ValueError(f'unsupported Cocotb module name: {cocotb_name!r}')
    executable = Path(frontend_path).absolute()
    if not executable.is_file() or not os.access(executable, os.X_OK):
        raise FileNotFoundError(f'neutral {frontend} executable unavailable: {executable}')

    wrapper = _neutral_wrapper(Path(top_folder).resolve(), key, top, frontend)
    generic_args = (_neutral_ghdl_generic_args(wrapper, top, job['design']['vhdl_generics'])
                    if frontend in {'ghdl', 'nvc'} else [])
    wrapper_sha256 = None
    if wrapper_generics:
        wrapper_args, wrapper_sha256 = _neutral_wrapper_local_generic_args(wrapper, wrapper_generics)
        generic_args.extend(wrapper_args)
    source_root = Path(core_directory).resolve()
    language_overrides = inputs.language_overrides
    sources = [(source_root / path, language_overrides.get(path, _HDL_EXTENSIONS.get(Path(path).suffix.lower())))
               for path in job['rtl_files']]
    supported = {'verilog', 'systemverilog'} if frontend == 'verilator' else {'vhdl'}
    if not sources or any(language not in supported for _, language in sources):
        raise ValueError(f'neutral {frontend} job requires nonempty, compatible HDL sources')
    tool_options = job.get('tool_options', {})
    defines = tool_options.get('defines', [])
    flags = tool_options.get('flags', [])
    standard = _neutral_stage_standard(frontend, flags)

    if frontend == 'verilator':
        internal = resolve_internal_rtl_directory(str(wrapper.parent))
        bridges = _processor_ci_bridges(internal, key)
        memory = _verification_memory(internal)
        sources.extend((path, 'systemverilog') for path in (*bridges, wrapper))
        language_args = _neutral_verilator_languages(sources, standard)
        defaults = ['-Wno-fatal', '-Wno-lint', '--trace', '--trace-structs']
        if key not in TRACE_UNDERSCORE_INCOMPATIBLE_CORES:
            defaults.append('--trace-underscore')
        if source_requires_timing(str(wrapper)) and '--no-timing' not in flags:
            defaults.append('--timing')
        wrapper_defines = [] if any(define.split('=', 1)[0] == 'SIMULATION' for define in defines) else ['-DSIMULATION']
        args = [*language_args, *(flag for flag in defaults if flag not in flags),
                *wrapper_defines, *('-D' + define for define in defines), *flags,
                *('-I' + str(source_root / path) for path in job['include_dirs'])]
        args_variable, cocotb_language = 'COMPILE_ARGS', 'verilog'
        source_assignments = [('VERILOG_SOURCES',
                               ' '.join(_neutral_make_source(path) for path, _ in sources))]
    else:
        if defines or job['include_dirs']:
            raise ValueError(f'neutral {frontend} does not support simulation defines or include directories')
        # Cocotb groups VHDL_SOURCES_<library> ahead of work, losing the
        # selected order when libraries interleave. Analyse each selected
        # source in a prerequisite, then let Cocotb compile the wrapper last.
        libraries = job['vhdl_libraries']
        ordered_sources: list[tuple[Path, str]] = []
        for path in job['rtl_files']:
            source = source_root / path
            _neutral_make_source(source)
            library = libraries.get(path, 'work')
            if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', library):
                raise ValueError(f'unsupported neutral {frontend} VHDL library name: {library!r}')
            ordered_sources.append((source, 'work' if library.lower() == 'work' else library))
        if frontend == 'nvc':
            args = [flag for flag in flags if flag == '--relaxed']
            extra_args = [f'--std={standard or "2008"}']
            args_variable = 'COMPILE_ARGS'
        else:
            args = flags if standard else ['--std=08', *flags]
            args_variable = 'GHDL_ARGS'
        cocotb_language = 'vhdl'
        source_assignments = [('VHDL_SOURCES', _neutral_make_source(wrapper))]

    output = Path(output_dir).resolve() / key
    destination = Path(makefile_path).absolute() if makefile_path is not None else output / f'{key}.mk'
    output.mkdir(parents=True, exist_ok=True)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open('w', encoding='utf-8') as makefile:
        makefile.write('# Makefile generated for a resolved neutral Inspector simulation job.\n')
        if wrapper_sha256 is not None:
            makefile.write(f'# PROCESSOR_CI_WRAPPER_SHA256 {wrapper_sha256}\n')
        makefile.write('PROCESSOR_CI_HASH := \\#\n')
        makefile.write(f'override SIM := {frontend}\n')
        makefile.write(f'override CMD := {_neutral_make_args([str(executable)])}\n')
        makefile.write(f'override TOPLEVEL_LANG := {cocotb_language}\n')
        makefile.write('override COCOTB_TOPLEVEL := processorci_top\n')
        makefile.write(f'override COCOTB_TEST_MODULES := {cocotb_name}\n')
        for variable, words in source_assignments:
            makefile.write(f'override {variable} := {words}\n')
        makefile.write(f'{args_variable} := {_neutral_make_args(args)}\n')
        if frontend == 'nvc':
            makefile.write(f'EXTRA_ARGS := {_neutral_make_args(extra_args)}\n')
        makefile.write(f'export OUTPUT_DIR := {_neutral_make_value(str(output))}\n')
        makefile.write(f'export OLLAMA := {bool(ollama_flag)}\n')
        makefile.write('override SIM_BUILD := sim_build\n')
        if frontend == 'verilator':
            makefile.write(f'COCOTB_PLUSARGS := {_neutral_make_args([f"+MEMORY_HEX={memory}"])}\n')
            _write_isolated_verilator_vpath(makefile, '$(CMD)')
        else:
            makefile.write('override TOPLEVEL_LIBRARY := work\n')
            if generic_args:
                makefile.write(f'override SIM_ARGS += {_neutral_make_args(generic_args)}\n')
            makefile.write('CUSTOM_COMPILE_DEPS += inspector_ordered_vhdl\n')
        makefile.write('include $(shell cocotb-config --makefiles)/Makefile.sim\n')
        if frontend in {'ghdl', 'nvc'}:
            # Cocotb's simulator Makefile assigns CMD during its include; restore
            # the selected executable for analyses and Cocotb's compile/run rules.
            makefile.write(f'override CMD := {_neutral_make_args([str(executable)])}\n')
            prerequisites = ' '.join(_neutral_make_source(path) for path, _ in ordered_sources)
            makefile.write(f'inspector_ordered_vhdl: {prerequisites} | $(SIM_BUILD)\n')
            for path, library in ordered_sources:
                if frontend == 'nvc':
                    makefile.write(
                        '\t$(CMD) $(EXTRA_ARGS) '
                        f'--work={library}:$(SIM_BUILD)/{library} -L $(SIM_BUILD) '
                        f'-a {_neutral_make_args([str(path)])} $(PRESERVE_CASE) $(COMPILE_ARGS)\n'
                    )
                else:
                    makefile.write(
                        '\t$(CMD) -a $(GHDL_ARGS) $(COMPILE_ARGS) '
                        f'--workdir=$(SIM_BUILD) -P$(SIM_BUILD) --work={library} '
                        f'{_neutral_make_args([str(path)])}\n'
                    )
    return str(destination)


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
    
