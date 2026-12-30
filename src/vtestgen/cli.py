"""Command-line interface for vtestgen."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from vtestgen import __version__
from vtestgen.generator import generate_cocotb, generate_testbench
from vtestgen.parser import parse_verilog_module


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser for vtestgen."""
    parser = argparse.ArgumentParser(
        prog="vtestgen",
        description="Generate a Verilog or cocotb testbench skeleton from a Verilog module file.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("input_file", help="Path to the Verilog (.v) source file")
    parser.add_argument(
        "-o",
        "--output",
        help="Optional output testbench file path (default: print to stdout)",
    )
    parser.add_argument(
        "--timescale",
        default="1ns/1ps",
        help="Verilog-only `timescale directive (default: 1ns/1ps)",
    )
    parser.add_argument(
        "--cocotb",
        action="store_true",
        help="Generate a Python test for cocotb 2.x instead of Verilog",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint."""
    parser = build_parser()
    args = parser.parse_args(argv)
    src_path = Path(args.input_file)

    if not src_path.is_file():
        print(f"Error: Input file not found: {src_path}", file=sys.stderr)
        return 2

    source = src_path.read_text(encoding="utf-8", errors="replace")
    try:
        mod = parse_verilog_module(source)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.cocotb:
        tb_code = generate_cocotb(mod)
    else:
        tb_code = generate_testbench(mod, timescale=args.timescale)

    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(tb_code, encoding="utf-8")
    else:
        print(tb_code, end="")

    return 0
