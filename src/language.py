"""Compatibility language label for the legacy flat-config CLI."""

from pathlib import Path

try:
    from .hdl_discovery import discover_source_hdl
except ImportError:  # Legacy ``python src/main.py`` entry point.
    from hdl_discovery import discover_source_hdl


def identify_language(directory: str, config_file: dict) -> str:
    """Classify configured sources without using file size or compilation order.

    The legacy route accepts configurations without ``top_module``. For those,
    retain its single-language label only when every configured source exists
    and all sources have the same known HDL language. Mixed or unavailable
    evidence returns ``Unknown``. A configured top uses exact declaration
    evidence, as in the neutral route.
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
    if result["hdl_status"] == "detected":
        return result["main_hdl"]
    if config_file.get("top_module") or config_file.get("pre_script"):
        return "Unknown"
    languages = result["simulation_hdls"]
    if (len(languages) == 1 and len(sources) > 0
            and all((root / source).is_file() for source in sources)
            and len(sources) == sum(1 for source in sources
                                   if Path(source).suffix.lower() in
                                   {".v", ".sv", ".vhd", ".vhdl"})):
        return languages[0]
    return "Unknown"
