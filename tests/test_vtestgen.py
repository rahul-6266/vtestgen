"""Tests for vtestgen parser, generator, and CLI."""

from __future__ import annotations

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from vtestgen.cli import main
from vtestgen.generator import generate_cocotb, generate_testbench
from vtestgen.parser import parse_verilog_module


SAMPLE_ALU = """
// Parameterized 8-bit counter
module counter #(
    parameter WIDTH = 8
) (
    input wire clk,
    input wire rst_n,
    input wire en,
    output reg [WIDTH-1:0] count
);
endmodule
"""


class TestVTestGen(unittest.TestCase):
    def test_parses_params_and_ports(self) -> None:
        mod = parse_verilog_module(SAMPLE_ALU)
        self.assertEqual(mod.name, "counter")
        self.assertEqual(len(mod.params), 1)
        self.assertEqual(mod.params[0].name, "WIDTH")
        self.assertEqual(mod.params[0].default_value, "8")
        self.assertEqual([p.name for p in mod.ports], ["clk", "rst_n", "en", "count"])
        self.assertEqual(mod.ports[3].width, "[WIDTH-1:0]")

    def test_generates_clock_reset_and_vcd(self) -> None:
        mod = parse_verilog_module(SAMPLE_ALU)
        tb = generate_testbench(mod)
        self.assertIn("module tb_counter;", tb)
        self.assertIn("localparam WIDTH = 8;", tb)
        self.assertIn("always #5 clk = ~clk;", tb)
        self.assertIn('$dumpfile("tb_counter.vcd");', tb)
        self.assertIn("rst_n = 1'b0;", tb)
        self.assertIn("rst_n = 1'b1;", tb)

    def test_cli_writes_output_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "adder.v"
            out = root / "tb_adder.v"
            src.write_text("module adder(input [3:0] a, input [3:0] b, output [4:0] sum); endmodule", encoding="utf-8")

            buf = io.StringIO()
            with redirect_stdout(buf):
                code = main([str(src), "-o", str(out)])

            self.assertEqual(code, 0)
            self.assertTrue(out.is_file())
            self.assertIn("module tb_adder;", out.read_text(encoding="utf-8"))

    def test_cocotb_clock_and_active_low_reset(self) -> None:
        tb = generate_cocotb(parse_verilog_module(SAMPLE_ALU))
        compile(tb, "test_counter.py", "exec")
        self.assertIn("@cocotb.test()", tb)
        self.assertIn("Clock(dut['clk'], 10", tb)
        self.assertIn("dut['en'].value = 0", tb)
        self.assertNotIn("dut['count'].value", tb)
        self.assertLess(tb.index("dut['rst_n'].value = 0"), tb.index("await Timer"))
        self.assertLess(tb.index("await Timer"), tb.index("dut['rst_n'].value = 1"))

    def test_cocotb_without_clock(self) -> None:
        mod = parse_verilog_module(
            "module block$1(input reset, input def, inout bus, output result); endmodule"
        )
        tb = generate_cocotb(mod)
        compile(tb, "test_block.py", "exec")
        self.assertNotIn("Clock", tb)
        self.assertIn("dut['def'].value = 0", tb)
        self.assertNotIn("dut['bus'].value", tb)
        self.assertLess(tb.index("dut['reset'].value = 1"), tb.index("dut['reset'].value = 0"))

    def test_cli_cocotb_stdout_and_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "adder.v"
            out = Path(tmp) / "tests" / "test_adder.py"
            src.write_text("module adder(input a, input b, output sum); endmodule", encoding="utf-8")
            buf = io.StringIO()
            with redirect_stdout(buf):
                self.assertEqual(main(["--cocotb", str(src)]), 0)
                stdout = buf.getvalue()
                self.assertEqual(main([str(src), "--cocotb", "-o", str(out)]), 0)
            self.assertIn("async def test_", stdout)
            self.assertEqual(buf.getvalue(), stdout)
            self.assertEqual(out.read_text(encoding="utf-8"), stdout)

    def test_missing_module_returns_error(self) -> None:
        with self.assertRaises(ValueError):
            parse_verilog_module("// empty file")


if __name__ == "__main__":
    unittest.main()
