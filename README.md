# vtestgen

**Lightweight, cross-platform Python CLI that parses Verilog modules and generates ready-to-simulate testbench skeletons.**

## Features

- Parses ANSI-style Verilog `module` declarations, parameters (`#(...)`), and port widths (`[7:0]`, `[WIDTH-1:0]`).
- Automatically detects clock (`clk`, `clock`) and reset (`rst`, `rst_n`) inputs to generate clock toggling and reset release sequences.
- Includes `$dumpfile` / `$dumpvars` VCD tracing for GTKWave and Icarus Verilog (`iverilog`).
- Zero external runtime dependencies (pure Python 3.10+ standard library).

## Installation

```bash
pip install -e .
```

## Usage

```bash
# Print testbench to stdout
vtestgen rtl/counter.v

# Write testbench to a file
vtestgen rtl/counter.v -o tb/tb_counter.v

# Generate a Python test instead of Verilog
vtestgen rtl/counter.v --cocotb -o tests/test_counter.py
```

The `--cocotb` skeleton initializes inputs and uses the same clock and reset
detection as the Verilog generator. Add your stimulus and assertions in
`test_dut`. Generation needs only Python; running the test requires cocotb
2.x and a simulator. The Python skeleton uses nanosecond delays; `--timescale`
only affects Verilog output.

## Running Tests

```bash
python -m unittest discover -s tests -v
```

## Known Limitations (v0.1.0)

- Targets ANSI-style Verilog-2001/SystemVerilog port declarations (`module name (input ...);`). Legacy Verilog-1995 non-ANSI port lists are not yet supported.
- Complex multi-line macro preprocessor directives (`ifdef`) are not evaluated.

## License

MIT — see [LICENSE](LICENSE).
