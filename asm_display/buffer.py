"""Prepare read-only assembly lines and maintain their independent viewport."""

from terminal_kernel.text import fit_row
from terminal_kernel.types import Span, Style
from viewport import TextViewport


class AssemblyBuffer(TextViewport):
    def header(self, width: int, running: bool, focused: bool = False):
        title = Style.HEADER_TITLE_FOCUS if focused else Style.HEADER_TITLE
        indicator = "  Running..." if running and width >= 20 else ""
        return fit_row((Span("Assembly", title), Span(indicator, Style.HEADER)), width, fill=Style.HEADER)
