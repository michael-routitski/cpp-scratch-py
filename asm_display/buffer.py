"""Prepare read-only assembly lines and maintain their independent viewport."""

from application.viewport import TextViewport
from asm_display.highlight import find_function_names, first_function_rows, highlight_assembly
from asm_display.postprocess import load_instruction_comments, annotate_assembly
from terminal_kernel.text import fit_row
from terminal_kernel.types import Span, Style


class AssemblyBuffer(TextViewport):
    def __init__(self):
        super().__init__()
        self.instruction_comments = load_instruction_comments()
        self.function_names = frozenset()
        self.first_function_rows = frozenset()

    def replace(self, lines):
        self.function_names = find_function_names(lines)
        self.first_function_rows = first_function_rows(lines, self.function_names)
        super().replace(lines)

    def annotate(self, lines):
        return annotate_assembly(lines, self.instruction_comments)

    def header_title(self, running: bool) -> str:
        return "Assembly" + ("  Running..." if running else "")

    def header(self, width: int, running: bool, focused: bool = False, margin: int = 0):
        style = Style.HEADER_ACTIVE if focused else Style.HEADER_INACTIVE
        title = self.header_title(running) if width >= 20 else "Assembly"
        return fit_row((Span(" " * margin, style), Span(title, style)), width, fill=style)

    def line_spans(self, line):
        return highlight_assembly(line, self.function_names)

    def line_spans_at(self, index):
        return highlight_assembly(self.lines[index], self.function_names, index in self.first_function_rows)
