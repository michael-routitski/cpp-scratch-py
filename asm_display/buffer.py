"""Prepare read-only assembly lines and maintain their independent viewport."""

from terminal_kernel.text import fit_row
from terminal_kernel.types import Span, Style
from viewport import TextViewport


class AssemblyBuffer(TextViewport):
    def header(self, width: int, running: bool, focused: bool = False):
        style = Style.HEADER_ACTIVE if focused else Style.HEADER_INACTIVE
        indicator = "  Running..." if running and width >= 20 else ""
        return fit_row((Span("Assembly" + indicator, style),), width, fill=style)
