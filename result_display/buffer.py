"""Represent the fixed command and status rows and scrollable run output."""

from terminal_kernel.text import fit_row
from terminal_kernel.types import Span, Style
from application.viewport import TextViewport
from result_display.errors import SourceErrorLocation, parse_source_error


class ResultBuffer(TextViewport):
    def __init__(self):
        super().__init__()
        self.command = ""
        self.success = None
        self.source = ""
        self.error_location: SourceErrorLocation | None = None

    def update(self, result):
        self.command = result.command
        self.success = result.success
        self.source = result.source
        self.error_location = parse_source_error(result.output) if not result.success else None
        self.replace(result.output)

    def header(self, width: int, focused: bool = False, margin: int = 0):
        style = Style.HEADER_ACTIVE if focused else Style.HEADER_INACTIVE
        command = f"  {self.command}" if self.command else ""
        return fit_row((Span(" " * margin, style), Span("Output", style), Span(command, style)), width, fill=style)

    def status(self, width: int, margin: int = 0, focused: bool = False):
        if self.success is None:
            text, style = "", Style.NORMAL
        else:
            text, style = ("Output", Style.SUCCESS) if self.success else ("Error", Style.ERROR)
        gutter_style = Style.GUTTER_ACTIVE if focused else Style.GUTTER_INACTIVE
        return (
            *fit_row((Span(" " * margin, gutter_style),), margin),
            *fit_row((Span(text, style),), width - margin),
        )
