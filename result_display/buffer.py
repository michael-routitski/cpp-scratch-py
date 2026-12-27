"""Represent the fixed command and status rows and scrollable run output."""

from terminal_kernel.text import fit_row
from terminal_kernel.types import Span, Style
from application.viewport import TextViewport


class ResultBuffer(TextViewport):
    def __init__(self):
        super().__init__()
        self.command = ""
        self.success = None

    def update(self, result):
        self.command = result.command
        self.success = result.success
        self.replace(result.output)

    def header(self, width: int, focused: bool = False, margin: int = 0):
        style = Style.HEADER_ACTIVE if focused else Style.HEADER_INACTIVE
        command = f"  {self.command}" if self.command else ""
        return fit_row((Span(" " * margin, style), Span("Output", style), Span(command, style)), width, fill=style)

    def status(self, width: int):
        if self.success is None:
            return fit_row((), width)
        text, style = ("Output", Style.SUCCESS) if self.success else ("Error", Style.ERROR)
        return fit_row((Span(text, style),), width)
