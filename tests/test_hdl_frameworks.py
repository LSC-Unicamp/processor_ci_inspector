"""Original framework recognition uses syntax from the configured source."""

import pytest

from src.hdl_frameworks import recognize_frameworks


@pytest.mark.parametrize(("source", "expected"), [
    ("import chisel3._\nclass Generator extends Module", "Scala (Chisel)"),
    ("import Chisel._\nclass Generator extends Module", "Scala (Chisel)"),
    ("class Generator extends _root_.chisel3.RawModule", "Scala (Chisel)"),
    (
        "import chisel3.{\n  RawModule => Hardware,\n  _\n}\n"
        "class Generator extends Hardware",
        "Scala (Chisel)",
    ),
    ("import spinal.core._\nclass VexRiscv(config: Config) extends Component", "SpinalHDL"),
    ("class Generator extends spinal.core.Component", "SpinalHDL"),
    ("import spinal.lib.*\nobject Generator { val fifo = StreamFifo(data, 4) }", "SpinalHDL"),
])
def test_scala_frameworks(source, expected):
    assert recognize_frameworks("Generator.scala", source) == {expected}


@pytest.mark.parametrize(("extension", "source", "expected"), [
    ("bsv", """
        package Board;
        module mkEmpty(Empty); endmodule
        module mkBoard(Empty);
            Reg#(Bit#(8)) count <- mkReg(0);
            rule increment;
                count <= count + 1;
            endrule
        endmodule
        endpackage
        """, "Bluespec"),
    ("bsv", """
        package Board;
        interface BoardIfc;
            method Bit#(8) value;
        endinterface
        endpackage
        """, "Bluespec"),
    ("bs", """
        package Board where

        mkBoard :: Module Empty
        mkBoard =
            module
                count :: Reg (Bit 8) <- mkReg 0
            rules
                "increment": when True ==> count := count + 1
            interface
                {}
        """, "Bluespec Classic"),
    ("bs", """
        package Board (BoardIfc) where

        interface BoardIfc =
            value :: Bit 8
        """, "Bluespec Classic"),
])
def test_bluespec_frameworks(extension, source, expected):
    assert recognize_frameworks(f"Board.{extension}", source) == {expected}


@pytest.mark.parametrize(("source", "framework"), [
    ("from amaranth.lib import wiring\nclass Minerva(wiring.Component): pass", "Amaranth"),
    ("import amaranth.lib.wiring as wiring\nclass Core(wiring.Component): pass", "Amaranth"),
    ("import amaranth.lib.wiring\nclass Core(amaranth.lib.wiring.Component): pass", "Amaranth"),
    ("from amaranth import *\nclass Core(Elaboratable): pass", "Amaranth"),
    ("import nmigen as hw\nclass Core(hw.Elaboratable): pass", "nMigen"),
    ("from migen.fhdl.module import Module as HWModule\nclass Core(HWModule): pass", "Migen"),
    ("from myhdl import block as hdl_block\n@hdl_block\ndef core(): pass", "MyHDL"),
    ("import myhdl as hw\n@hw.always_seq(clock.posedge, reset=None)\ndef advance(): pass", "MyHDL"),
    ("import pyrtl as rtl\ndin = rtl.Input(8, 'din')", "PyRTL"),
    ("from pyrtl import Register as HardwareReg\nvalue = HardwareReg(8)", "PyRTL"),
    ("from pymtl3.dsl import Component as C\nclass Core(C): pass", "PyMTL3"),
    ("def build():\n    from migen import Module as Hardware\n    return Hardware()", "Migen"),
])
def test_python_frameworks(source, framework):
    assert recognize_frameworks("core.py", source) == {f"Python ({framework})"}


@pytest.mark.parametrize(("path", "source"), [
    ("Helper.scala", "class Helper extends Module"),
    ("Helper.scala", "import chisel3._\nobject Builder { val stage = new PlainBuilder }"),
    ("Helper.scala", "import chisel3.util._\nclass Helper extends Module"),
    ("Helper.scala", "import chisel3._\nobject Helper { def Wire() = 0 }"),
    ("Helper.scala", "import chisel3._\nimport ordinary.Module\nclass Helper extends Module"),
    ("Helper.scala", "import chisel3.{Module => _, _}\nclass Helper extends Module"),
    ("Helper.scala", 'val text = """\nimport chisel3._\nclass Toy extends Module\n"""'),
    ("Helper.scala", "/* /* nested */ import spinal.core._\nclass Toy extends Component */"),
    ("Helper.scala", "// import spinal.core._\nclass Toy extends Component"),
    ("helper.py", "class Helper(Module): pass\ndef helper(): return Signal()"),
    ("helper.py", "from myhdl import Signal\n@block\ndef other(): pass"),
    ("helper.py", "from amaranth.sim import Simulator\nclass Helper(Elaboratable): pass"),
    ("helper.py", "from .amaranth import Elaboratable\nclass Helper(Elaboratable): pass"),
    ("helper.py", "def utility():\n    import amaranth as hdl\nclass Helper(hdl.Elaboratable): pass"),
    ("helper.py", "import amaranth as hdl\ndef utility(hdl): return hdl.Signal()"),
    ("helper.py", "import amaranth as hdl\nhdl = ordinary\nvalue = hdl.Signal()"),
    ("helper.py", '"""from migen import Module\nclass Fake(Module): pass"""'),
    ("helper.py", "# from amaranth import Elaboratable\nclass Fake(Elaboratable): pass"),
    ("helper.py", "from amaranth import Elaboratable\nclass Broken(Elaboratable"),
    ("board.bsv", "module board(input logic clock); endmodule"),
    ("board.bsv", '/* module mkBoard(Empty); rule clear; endrule endmodule */'
                  'String s = "interface Board; method Action reset; endinterface";'),
    ("board.bs", "package Board where\nplain :: Bool\nplain = True"),
    ("board.bs", "package Board where\n{- {- nested -} mkBoard :: Module Empty\n"
                 "mkBoard = module\n  rules when True ==> noAction\n-}"),
    ("Vector.bs", "# This file intentionally left blank"),
    ("board.sv", "// Generated by Chisel\nmodule unrelated_top; endmodule"),
    ("board.fir", "FIRRTL version 3.0.0\ncircuit Board:\n  module Board:"),
    ("board.il", "module Board\nend"),
    ("board.mlir", "hw.module @Board() {}"),
])
def test_non_framework_source(path, source):
    assert recognize_frameworks(path, source) == set()


def test_multiple_frameworks_in_one_scala_source():
    assert recognize_frameworks(
        "mixed.scala",
        "class First extends chisel3.Module\nclass Second extends spinal.core.Component",
    ) == {"Scala (Chisel)", "SpinalHDL"}


def test_multiple_frameworks_with_python_import_fallback():
    assert recognize_frameworks(
        "mixed.py",
        "try:\n    import amaranth as hdl\nexcept ImportError:\n    import nmigen as hdl\n"
        "class Core(hdl.Elaboratable): pass",
    ) == {"Python (Amaranth)", "Python (nMigen)"}
