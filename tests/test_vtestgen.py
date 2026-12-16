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
from vtestgen.generator import generate_testbench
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

    def test_parses_systemverilog_bit_and_int_ports(self) -> None:
        mod = parse_verilog_module(
            """
            module example(
                input bit ready,
                input bit [3:0] mode, fallback_mode,
                input int unsigned count,
                output int total, previous_total,
                output logic signed [7:0] delta
            );
            endmodule
            """
        )
        self.assertEqual(
            [(p.name, p.direction, p.width) for p in mod.ports],
            [
                ("ready", "input", ""),
                ("mode", "input", "[3:0]"),
                ("fallback_mode", "input", "[3:0]"),
                ("count", "input", "[31:0]"),
                ("total", "output", "[31:0]"),
                ("previous_total", "output", "[31:0]"),
                ("delta", "output", "[7:0]"),
            ],
        )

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

    def test_missing_module_returns_error(self) -> None:
        with self.assertRaises(ValueError):
            parse_verilog_module("// empty file")


if __name__ == "__main__":
    unittest.main()
