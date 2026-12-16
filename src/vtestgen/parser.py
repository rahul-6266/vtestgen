"""Static Verilog module header parser (ANSI-style ports and parameters)."""

from __future__ import annotations

import re
from dataclasses import dataclass

COMMENT_LINE_RE = re.compile(r"//.*?$", re.MULTILINE)
COMMENT_BLOCK_RE = re.compile(r"/\*.*?\*/", re.DOTALL)
MODULE_RE = re.compile(
    r"\bmodule\s+([A-Za-z_][A-Za-z0-9_$]*)\s*"
    r"(?:#\s*\((.*?)\)\s*)?"
    r"\((.*?)\)\s*;",
    re.DOTALL,
)
PARAM_RE = re.compile(
    r"\bparameter\s+(?:[A-Za-z_][A-Za-z0-9_]*\s+)?([A-Za-z_][A-Za-z0-9_$]*)\s*=\s*([^,\n]+)"
)
PORT_RE = re.compile(
    r"^\s*(input|output|inout)\s+"
    r"((?:(?:wire|reg|logic|bit|int|signed|unsigned)\s+)*)"
    r"(\[[^\]]+\])?\s*"
    r"(.+?)\s*$"
)


@dataclass(frozen=True)
class VerilogParam:
    """Represents a Verilog module parameter."""

    name: str
    default_value: str


@dataclass(frozen=True)
class VerilogPort:
    """Represents a Verilog module port."""

    direction: str  # "input" | "output" | "inout"
    width: str      # e.g. "[7:0]" or ""
    name: str


@dataclass(frozen=True)
class VerilogModule:
    """Parsed Verilog module interface."""

    name: str
    params: tuple[VerilogParam, ...]
    ports: tuple[VerilogPort, ...]


def strip_comments(source: str) -> str:
    """Remove // and /* ... */ comments from Verilog source."""
    no_block = COMMENT_BLOCK_RE.sub("", source)
    return COMMENT_LINE_RE.sub("", no_block)


def _parse_params(param_block: str | None) -> tuple[VerilogParam, ...]:
    if not param_block:
        return ()
    params: list[VerilogParam] = []
    for chunk in param_block.split(","):
        match = PARAM_RE.search(chunk.strip())
        if match:
            params.append(VerilogParam(name=match.group(1), default_value=match.group(2).strip()))
    return tuple(params)


def _parse_ports(port_block: str) -> tuple[VerilogPort, ...]:
    ports: list[VerilogPort] = []
    last_direction = "input"
    last_width = ""

    for raw_item in port_block.split(","):
        item = raw_item.strip()
        if not item:
            continue
        match = PORT_RE.match(item)
        if match:
            last_direction = match.group(1)
            qualifiers = match.group(2).split()
            last_width = (match.group(3) or "").strip()
            if not last_width and "int" in qualifiers:
                last_width = "[31:0]"
            names_part = match.group(4)
        else:
            names_part = item

        for raw_name in names_part.split():
            clean_name = raw_name.strip().rstrip(";")
            if clean_name and re.match(r"^[A-Za-z_][A-Za-z0-9_$]*$", clean_name):
                ports.append(VerilogPort(direction=last_direction, width=last_width, name=clean_name))

    return tuple(ports)


def parse_verilog_module(source: str) -> VerilogModule:
    """Parse the first Verilog module declaration found in `source`."""
    cleaned = strip_comments(source)
    match = MODULE_RE.search(cleaned)
    if not match:
        raise ValueError("No ANSI-style Verilog `module ... (...);` declaration found.")

    module_name = match.group(1)
    params = _parse_params(match.group(2))
    ports = _parse_ports(match.group(3))
    return VerilogModule(name=module_name, params=params, ports=ports)
