"""Verilog testbench generator."""

from __future__ import annotations

from vtestgen.parser import VerilogModule

CLOCK_NAMES: frozenset[str] = frozenset({"clk", "clock", "i_clk", "clk_i"})
RESET_NAMES: frozenset[str] = frozenset({"rst", "rst_n", "reset", "reset_n", "i_rst", "rst_i"})


def _find_clock_port(mod: VerilogModule) -> str | None:
    for port in mod.ports:
        if port.direction == "input" and port.name.lower() in CLOCK_NAMES:
            return port.name
    return None


def _find_reset_port(mod: VerilogModule) -> str | None:
    for port in mod.ports:
        if port.direction == "input" and port.name.lower() in RESET_NAMES:
            return port.name
    return None


def generate_testbench(mod: VerilogModule, timescale: str = "1ns/1ps") -> str:
    """Generate a ready-to-simulate Verilog testbench for `mod`."""
    tb_name = f"tb_{mod.name}"
    clk_port = _find_clock_port(mod)
    rst_port = _find_reset_port(mod)

    lines: list[str] = [
        f"`timescale {timescale}",
        "",
        f"module {tb_name};",
        "",
    ]

    if mod.params:
        lines.append("    // Parameters")
        for p in mod.params:
            lines.append(f"    localparam {p.name} = {p.default_value};")
        lines.append("")

    lines.append("    // Signals")
    for port in mod.ports:
        decl_type = "reg" if port.direction == "input" else "wire"
        width_str = f"{port.width} " if port.width else ""
        lines.append(f"    {decl_type} {width_str}{port.name};")
    lines.append("")

    if mod.params:
        param_map = ", ".join(f".{p.name}({p.name})" for p in mod.params)
        lines.append(f"    {mod.name} #({param_map}) dut (")
    else:
        lines.append(f"    {mod.name} dut (")

    for idx, port in enumerate(mod.ports):
        comma = "," if idx < len(mod.ports) - 1 else ""
        lines.append(f"        .{port.name}({port.name}){comma}")
    lines.extend(["    );", ""])

    if clk_port:
        lines.extend([
            "    // Clock generation (100 MHz)",
            f"    initial {clk_port} = 1'b0;",
            f"    always #5 {clk_port} = ~{clk_port};",
            "",
        ])

    lines.extend([
        "    // Stimulus and VCD dump",
        "    initial begin",
        f'        $dumpfile("{tb_name}.vcd");',
        f"        $dumpvars(0, {tb_name});",
        "",
    ])

    for port in mod.ports:
        if port.direction == "input" and port.name != clk_port:
            if port.name == rst_port and "n" in port.name.lower():
                lines.append(f"        {port.name} = 1'b0;")
            elif port.name == rst_port:
                lines.append(f"        {port.name} = 1'b1;")
            else:
                lines.append(f"        {port.name} = 0;")

    if rst_port:
        rst_release = "1'b1" if "n" in rst_port.lower() else "1'b0"
        lines.extend([
            "        #20;",
            f"        {rst_port} = {rst_release};",
        ])

    lines.extend([
        "",
        "        // TODO: Add test vectors and self-checking assertions here",
        "        #100;",
        "        $finish;",
        "    end",
        "",
        "endmodule",
        "",
    ])

    return "\n".join(lines)


def generate_cocotb(mod: VerilogModule) -> str:
    """Generate a cocotb 2.x test without requiring cocotb at generation time."""
    clk_port = _find_clock_port(mod)
    rst_port = _find_reset_port(mod)
    reset_active = 0 if rst_port and rst_port.lower().endswith("_n") else 1
    lines = ["import cocotb"]
    if clk_port:
        lines.append("from cocotb.clock import Clock")
    lines.extend([
        "from cocotb.triggers import Timer",
        "",
        "",
        "@cocotb.test()",
        "async def test_dut(dut):",
    ])

    # Indexing also handles HDL names that are not valid Python identifiers.
    for port in mod.ports:
        if port.direction == "input" and port.name != clk_port:
            value = reset_active if port.name == rst_port else 0
            lines.append(f"    dut[{port.name!r}].value = {value}")

    if clk_port:
        lines.append(f'    Clock(dut[{clk_port!r}], 10, unit="ns").start(start_high=False)')
    if rst_port:
        lines.extend([
            '    await Timer(20, unit="ns")',
            f"    dut[{rst_port!r}].value = {1 - reset_active}",
        ])

    lines.extend([
        "    # TODO: Drive test vectors and check the outputs here.",
        '    await Timer(100, unit="ns")',
        "",
    ])
    return "\n".join(lines)
