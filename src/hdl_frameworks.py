"""Recognize hardware frameworks in configured original-source text."""

from __future__ import annotations

import ast
import re
from collections import defaultdict, deque
from collections.abc import Iterator
from pathlib import PurePath


_SCALA_LABELS = {"chisel3": "Scala (Chisel)", "Chisel": "Scala (Chisel)",
                 "spinal.core": "SpinalHDL", "spinal.lib": "SpinalHDL"}
_SCALA_BASES = {
    "chisel3": {"Module", "RawModule", "MultiIOModule", "BlackBox", "Bundle", "Record"},
    "Chisel": {"Module", "BlackBox", "Bundle"},
    "spinal.core": {"Component", "BlackBox", "Bundle", "Area"},
    "spinal.lib": {"Stream", "Flow"},
}
_SCALA_CONSTRUCTORS = {
    "chisel3": {"IO", "Reg", "RegInit", "RegNext", "Wire", "WireDefault"},
    "Chisel": {"Reg", "RegInit", "RegNext", "Wire"},
    "spinal.core": {"Reg", "RegInit", "RegNext", "RegNextWhen", "ClockDomain"},
    "spinal.lib": {"Stream", "Flow", "StreamFifo", "StreamFifoCC"},
}
_SCALA_REF = r"[A-Za-z_][\w$]*(?:[ \t]*\.[ \t]*[A-Za-z_][\w$]*)*"
_SCALA_IMPORT_ITEM = rf"{_SCALA_REF}(?:[ \t]*\.[ \t]*(?:\*|\{{[^{{}}]*\}}))?"
_SCALA_IMPORT = re.compile(
    rf"\bimport\s+({_SCALA_IMPORT_ITEM}(?:[ \t]*,\s*{_SCALA_IMPORT_ITEM})*)"
)
_SCALA_BASE = re.compile(rf"\b(?:extends|with|new)\s+(?P<reference>{_SCALA_REF})")
_SCALA_CONSTRUCTOR = re.compile(
    rf"(?<![\w$.])(?:(?P<declaration>def|class|trait|object)\s+)?(?P<reference>{_SCALA_REF})\s*\("
)

_PYTHON_LABELS = {
    "amaranth": "Python (Amaranth)", "nmigen": "Python (nMigen)",
    "migen": "Python (Migen)", "myhdl": "Python (MyHDL)",
    "pyrtl": "Python (PyRTL)", "pymtl3": "Python (PyMTL3)",
}
_PYTHON_BASES = {
    "amaranth": {"Elaboratable", "hdl.Elaboratable", "lib.wiring.Component"},
    "nmigen": {"Elaboratable", "hdl.Elaboratable", "hdl.ir.Elaboratable"},
    "migen": {"Module", "fhdl.module.Module"},
    "pymtl3": {"Component", "dsl.Component"},
}
_PYTHON_CONSTRUCTORS = {
    "amaranth": {"Module", "Signal", "hdl.Module", "hdl.Signal",
                 "hdl.dsl.Module", "hdl.ast.Signal"},
    "nmigen": {"Module", "Signal", "hdl.Module", "hdl.Signal",
               "hdl.dsl.Module", "hdl.ast.Signal"},
    "migen": {"Module", "Signal", "fhdl.module.Module", "fhdl.structure.Signal"},
    "myhdl": {"Signal", "ResetSignal", "TristateSignal"},
    "pyrtl": {"Input", "Output", "Register", "WireVector", "MemBlock", "RomBlock",
              "wire.Input", "wire.Output", "wire.Register", "wire.WireVector",
              "memory.MemBlock", "memory.RomBlock"},
    "pymtl3": {"Wire", "InPort", "OutPort", "dsl.Wire", "dsl.InPort", "dsl.OutPort"},
}
_MYHDL_DECORATORS = {"myhdl": {"block", "instance", "always", "always_comb", "always_seq"}}
_PYTHON_SCOPES = (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)

_SCALA_MASK = re.compile(r'//|/\*|"""|"|\x27(?:\\.|[^\x27\\\n])\x27|`[^`\n]*`')
_BSV_MASK = re.compile(r'//|/\*|"')
_CLASSIC_MASK = re.compile(r'--|\{-|"')
_DOUBLE_QUOTE = re.compile(r'\\.|"', re.DOTALL)

_BSV_MODULE = re.compile(r"\bmodule\s+[A-Za-z_]\w*(?=\s|#|\()")
_BSV_ENDMODULE = re.compile(r"\bendmodule\b")
_BSV_RULE = re.compile(r"\brule\s+[A-Za-z_]\w*\b")
_BSV_ENDRULE = re.compile(r"\bendrule\b")
_BSV_INTERFACE = re.compile(r"\binterface\s+[A-Za-z_]\w*\s*[;#]")
_BSV_ENDINTERFACE = re.compile(r"\bendinterface\b")
_BSV_METHOD = re.compile(r"\bmethod\b")
_BSV_CONSTRUCT = re.compile(
    r"\b(?:method\s+(?:Action|ActionValue)\b|provisos\s*\("
    r"|(?:Reg|Wire|RWire|FIFO|FIFOF)\s*#\s*\(|deriving\s*\(\s*Bits\b)"
)
_CLASSIC_PACKAGE = re.compile(r"\A\s*package\s+[A-Z]\w*\s*(?:\([^;=]*\)\s*)?where\b")
_CLASSIC_MODULE = re.compile(r"\b[A-Za-z_]\w*\s*::\s*(?:Prelude\.)?Module\b")
_CLASSIC_MODULE_BODY = re.compile(r"=\s*module\b")
_CLASSIC_RULES = re.compile(r"\brules\b")
_CLASSIC_WHEN = re.compile(r"\bwhen\b")
_CLASSIC_INTERFACE = re.compile(r"\binterface\s+[A-Z]\w*\s*=\s*[\w{]")
_CLASSIC_HDL_TYPE = re.compile(r"\b(?:Bit\s+\d+|(?:Prelude\.)?Action\b)")


def _block_end(source: str, start: int, opening: str, closing: str) -> int:
    depth = 1
    delimiters = re.compile(f"{re.escape(opening)}|{re.escape(closing)}")
    for match in delimiters.finditer(source, start):
        depth += 1 if match.group() == opening else -1
        if depth == 0:
            return match.end()
    return len(source)


def _code_only(source: str, markers: re.Pattern[str]) -> str:
    """Mask comments and literals while preserving token boundaries."""
    pieces = []
    offset = 0
    while match := markers.search(source, offset):
        start, end = match.span()
        pieces.append(source[offset:start])
        marker = match.group()
        if marker in {"//", "--"}:
            end = source.find("\n", end)
            if end == -1:
                end = len(source)
        elif marker in {"/*", "{-"}:
            end = _block_end(source, end, marker, "*/" if marker == "/*" else "-}")
        elif marker == '"""':
            closing = source.find(marker, end)
            end = len(source) if closing == -1 else closing + len(marker)
        elif marker == '"':
            end = len(source)
            for delimiter in _DOUBLE_QUOTE.finditer(source, match.end()):
                if delimiter.group() == '"':
                    end = delimiter.end()
                    break
        pieces.append(re.sub(r"[^\n]", " ", source[start:end]))
        offset = end
    pieces.append(source[offset:])
    return "".join(pieces)


def _scala_imports(code: str) -> tuple[dict[str, str], dict[str, set[str]]]:
    aliases = {}
    wildcards = {}
    for declaration in _SCALA_IMPORT.finditer(code):
        for item in re.finditer(_SCALA_IMPORT_ITEM, declaration.group(1)):
            path, _, selectors = item.group().partition("{")
            path = re.sub(r"\s+", "", path).removeprefix("_root_.")
            if selectors:
                package = path.removesuffix(".")
                excluded = set()
                for selector in selectors.removesuffix("}").split(","):
                    parts = re.split(r"\s*(?:=>|\bas\b)\s*", selector.strip(), maxsplit=1)
                    member, alias = parts[0], parts[-1]
                    if member in {"_", "*"}:
                        wildcards[package] = excluded
                    elif alias != "_":
                        aliases[alias] = f"{package}.{member}"
                    if member != alias:
                        excluded.add(member)
                continue
            package, _, member = path.rpartition(".")
            if member in {"_", "*"}:
                wildcards[package] = set()
            else:
                aliases[member] = path
    return aliases, wildcards


def _scala_frameworks(code: str) -> set[str]:
    aliases, wildcards = _scala_imports(code)
    code = _SCALA_IMPORT.sub(" ", code)
    labels = set()
    for pattern, symbols in ((_SCALA_BASE, _SCALA_BASES), (_SCALA_CONSTRUCTOR, _SCALA_CONSTRUCTORS)):
        for evidence in pattern.finditer(code):
            if evidence.groupdict().get("declaration"):
                continue
            reference = re.sub(r"\s+", "", evidence["reference"]).removeprefix("_root_.")
            prefix, dot, suffix = reference.partition(".")
            if prefix in aliases:
                paths = [aliases[prefix] + dot + suffix]
            elif dot:
                paths = [reference]
            else:
                paths = [f"{package}.{prefix}" for package, excluded in wildcards.items()
                         if prefix not in excluded]
            for path in paths:
                package, _, symbol = path.rpartition(".")
                if symbol in symbols.get(package, ()):
                    labels.add(_SCALA_LABELS[package])
    return labels


def _python_ref(node: ast.expr) -> str:
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if not isinstance(node, ast.Name):
        return ""
    parts.append(node.id)
    return ".".join(reversed(parts))


def _python_scope_nodes(body: list[ast.stmt]) -> Iterator[ast.AST]:
    """Walk this scope, including nested definitions' bases and decorators."""
    pending = deque(body)
    while pending:
        node = pending.popleft()
        yield node
        if isinstance(node, _PYTHON_SCOPES):
            body_nodes = set(node.body)
            pending.extend(child for child in ast.iter_child_nodes(node) if child not in body_nodes)
        else:
            pending.extend(ast.iter_child_nodes(node))


def _python_scope_frameworks(
    body: list[ast.stmt], parent_aliases: dict[str, set[str]], parent_wildcards: set[str],
) -> set[str]:
    imports = defaultdict(set)
    wildcards = parent_wildcards.copy()
    shadowed = set()
    nested_scopes = []
    nodes = list(_python_scope_nodes(body))
    for node in nodes:
        if isinstance(node, ast.Import):
            for name in node.names:
                local = name.asname or name.name.partition(".")[0]
                imports[local].add(name.name if name.asname else local)
        elif isinstance(node, ast.ImportFrom):
            for name in node.names:
                if name.name == "*" and node.level == 0 and node.module:
                    wildcards.add(node.module)
                elif name.name != "*":
                    local = name.asname or name.name
                    if node.level == 0 and node.module:
                        imports[local].add(f"{node.module}.{name.name}")
                    else:
                        shadowed.add(local)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            shadowed.add(node.id)
        elif isinstance(node, _PYTHON_SCOPES):
            nested_scopes.append(node)

    aliases = parent_aliases | imports | {name: set() for name in shadowed}
    labels = set()
    for node in nodes:
        if isinstance(node, ast.ClassDef):
            references, symbols = node.bases, _PYTHON_BASES
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            references = [item.func if isinstance(item, ast.Call) else item
                          for item in node.decorator_list]
            symbols = _MYHDL_DECORATORS
        elif isinstance(node, ast.Call):
            references, symbols = [node.func], _PYTHON_CONSTRUCTORS
        else:
            continue
        for reference in references:
            name = _python_ref(reference)
            local, dot, suffix = name.partition(".")
            if local in aliases:
                paths = [path + dot + suffix for path in aliases[local]]
            else:
                paths = [f"{module}.{name}" for module in wildcards]
            for path in paths:
                root, _, member = path.partition(".")
                if member in symbols.get(root, ()):
                    labels.add(_PYTHON_LABELS[root])

    for scope in nested_scopes:
        local_aliases = aliases
        if isinstance(scope, (ast.FunctionDef, ast.AsyncFunctionDef)):
            local_aliases = aliases | {
                item.arg: set() for item in ast.iter_child_nodes(scope.args)
                if isinstance(item, ast.arg)
            }
        labels.update(_python_scope_frameworks(scope.body, local_aliases, wildcards))
    return labels


def _python_frameworks(source: str) -> set[str]:
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError):
        return set()
    return _python_scope_frameworks(tree.body, {}, set())


def _bsv_sections(
    code: str, opening: re.Pattern[str], closing: re.Pattern[str],
) -> Iterator[tuple[int, int]]:
    offset = 0
    while begin := opening.search(code, offset):
        end = closing.search(code, begin.end())
        if not end:
            break
        yield begin.end(), end.start()
        offset = end.end()


def _bluespec_systemverilog(code: str) -> bool:
    for start, end in _bsv_sections(code, _BSV_INTERFACE, _BSV_ENDINTERFACE):
        if _BSV_METHOD.search(code, start, end):
            return True
    for start, end in _bsv_sections(code, _BSV_MODULE, _BSV_ENDMODULE):
        rule = _BSV_RULE.search(code, start, end)
        if _BSV_CONSTRUCT.search(code, start, end) or (
            rule and _BSV_ENDRULE.search(code, rule.end(), end)
        ):
            return True
    return False


def _bluespec_classic(code: str) -> bool:
    if not _CLASSIC_PACKAGE.search(code):
        return False
    if _CLASSIC_MODULE.search(code) and _CLASSIC_MODULE_BODY.search(code):
        return True
    if _CLASSIC_INTERFACE.search(code) and _CLASSIC_HDL_TYPE.search(code):
        return True
    rules = _CLASSIC_RULES.search(code)
    when = _CLASSIC_WHEN.search(code, rules.end()) if rules else None
    return bool(when and "==>" in code[when.end():])


def recognize_frameworks(path: str, source: str) -> set[str]:
    """Return the original hardware frameworks evidenced by one source file."""
    extension = PurePath(path).suffix.lower()
    if extension == ".py":
        return _python_frameworks(source)
    if extension == ".scala":
        return _scala_frameworks(_code_only(source, _SCALA_MASK))
    if extension == ".bsv" and _bluespec_systemverilog(_code_only(source, _BSV_MASK)):
        return {"Bluespec"}
    if extension == ".bs" and _bluespec_classic(_code_only(source, _CLASSIC_MASK)):
        return {"Bluespec Classic"}
    return set()
