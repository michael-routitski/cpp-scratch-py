"""Prepare read-only assembly lines and maintain their independent viewport."""

from terminal_kernel.text import fit_row
from terminal_kernel.types import Span
from viewport import TextViewport


class AssemblyBuffer(TextViewport):
    def header(self, width: int, running: bool):
        indicator = "  Running…" if running and width >= 18 else ""
        return fit_row((Span("Assembly" + indicator),), width)
