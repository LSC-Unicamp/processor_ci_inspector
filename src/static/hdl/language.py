"""Compatibility language label for the legacy flat-config CLI."""

import logging
from pathlib import Path

try:
    from .discovery import discover_source_hdl
except ImportError:  # Legacy ``python src/main.py`` entry point.
    from hdl_discovery import discover_source_hdl


def identify_language(directory: str, config_file: dict) -> str:
    """Classify configured sources without using file size or compilation order.

    The legacy route accepts configurations without ``top_module``. For those,
    retain its single-language label only when every configured source exists
    and all sources have the same known HDL language. Mixed or unavailable
    evidence returns ``Unknown``. A configured direct RTL top must resolve
    exactly, then its label uses the whole authored source-set compile dialect.
    Generated flat configs use the selected simulation RTL language for legacy
    simulator routing only.
    """
    root = Path(directory)
    if not root.is_dir():
        return "Unknown"
    sources = [entry["file"] if isinstance(entry, dict) else entry
               for entry in config_file.get("files", [])]
    result = discover_source_hdl(
        root, top=config_file.get("top_module"), sources=sources,
        overrides=config_file.get("language_overrides", {}),
        original_sources=config_file.get("source_files"),
        generated=bool(config_file.get("pre_script")),
    )
    languages = result["simulation_hdls"]
    if config_file.get("pre_script"):
        unavailable = [source for source in sources if not (root / source).is_file()]
        if unavailable:
            logging.warning("Legacy generated RTL unavailable: %s", ", ".join(unavailable))
            return "Unknown"
        if not sources or any(Path(source).suffix.lower() not in
                              {".v", ".sv", ".vhd", ".vhdl"} for source in sources):
            logging.warning("Legacy generated RTL has unsupported or empty simulation files")
            return "Unknown"
        if len(languages) == 1:
            return languages[0]
        if set(languages) == {"Verilog", "SystemVerilog"}:
            logging.warning("Legacy generated RTL mixes Verilog and SystemVerilog; "
                            "using SystemVerilog simulator routing")
            return "SystemVerilog"
        logging.warning("Legacy generated RTL mixes incompatible simulation languages: %s",
                        ", ".join(languages))
        return "Unknown"
    if result["hdl_status"] == "detected":
        return result["main_hdl"]
    if config_file.get("top_module"):
        return "Unknown"
    if (len(languages) == 1 and len(sources) > 0
            and all((root / source).is_file() for source in sources)
            and len(sources) == sum(1 for source in sources
                                   if Path(source).suffix.lower() in
                                   {".v", ".sv", ".vhd", ".vhdl"})):
        return languages[0]
    return "Unknown"
