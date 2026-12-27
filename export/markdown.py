"""Serialize a viewport-independent scratchpad snapshot as fenced Markdown."""

import re
from dataclasses import dataclass

from compiler.models import RunResult


@dataclass(frozen=True)
class ExportSnapshot:
    source: str
    result: RunResult | None


def format_markdown(snapshot: ExportSnapshot) -> str:
    result = snapshot.result
    sections = ["# C++ scratchpad"]
    if result is None:
        sections.append("No run has completed.")
    elif result.source != snapshot.source:
        sections.append("Source has changed since the displayed run.")
    command = result.command if result else ""
    assembly = "\n".join(result.assembly) if result else ""
    output = "\n".join(result.output) if result else ""
    output_header = "Error" if result and not result.success else "Output"
    sections.extend((
        section("Compiler command", "sh", command),
        section("Source", "cpp", snapshot.source),
        section("Assembly", "asm", assembly),
        section(output_header, "text", output),
    ))
    return "\n\n".join(sections) + "\n"


def section(title: str, language: str, content: str) -> str:
    content = content.replace("\r\n", "\n").replace("\r", "\n")
    longest = max((len(run.group()) for run in re.finditer(r"`+", content)), default=0)
    fence = "`" * max(3, longest + 1)
    if content and not content.endswith("\n"):
        content += "\n"
    return f"## {title}\n\n{fence}{language}\n{content}{fence}"
