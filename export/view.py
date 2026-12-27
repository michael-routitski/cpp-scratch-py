"""Edit the export path and prepare footer controls, feedback, and caret."""

from control_rows import ControlRow
from terminal_kernel.text import cell_width, fit_row
from terminal_kernel.types import Control, Span

SAVE = Control("save", "[Save]")
EXPORT_HEADER = "Export md to dir "


class ExportView:
    def __init__(self):
        self.directory = ""
        self.column = self.left = 0
        self.feedback = ""

    def key(self, key) -> None:
        if key.name == "left":
            self.column = max(0, self.column - 1)
        elif key.name == "right":
            self.column = min(len(self.directory), self.column + 1)
        elif key.name == "home":
            self.column = 0
        elif key.name == "end":
            self.column = len(self.directory)
        elif key.name == "backspace" and self.column:
            self.replace(self.column - 1, self.column, "")
        elif key.name == "delete":
            self.replace(self.column, self.column + 1, "")
        elif key.name == "text":
            self.replace(self.column, self.column, key.text)

    def replace(self, start: int, stop: int, text: str) -> None:
        self.directory = self.directory[:start] + text + self.directory[stop:]
        self.column = start + len(text)

    def header(self, width: int) -> ControlRow:
        if self.feedback:
            label_width = len(EXPORT_HEADER) + len(SAVE.label) + 2
            if label_width + cell_width(self.feedback) > width:
                return ControlRow(self.feedback)
        feedback = f"  {self.feedback}" if self.feedback else ""
        return ControlRow(EXPORT_HEADER, (SAVE,), fixed_text=feedback)

    def field(self, width: int):
        caret = cell_width(self.directory[:self.column])
        self.left = min(self.left, max(0, cell_width(self.directory) - width + 1))
        self.left = max(0, min(self.left, caret), caret - width + 1)
        return fit_row((Span(self.directory),), width, self.left), caret - self.left

    def place_caret(self, column: int) -> None:
        target = self.left + column
        cells = 0
        for index, character in enumerate(self.directory):
            cells += cell_width(character, cells)
            if cells > target:
                self.column = index
                return
        self.column = len(self.directory)
