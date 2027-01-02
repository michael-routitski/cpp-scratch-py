"""Edit the export directory-or-file path and prepare footer controls, feedback, and caret."""

from config.settings import PATH_GUTTER
from application.control_rows import ControlRow
from terminal_kernel.text import cell_width, fit_row
from terminal_kernel.types import Control, Span, Style

EXPORT_MD = Control("export_md", "[Complete - md]")
SAVE_CPP = Control("save_cpp", "[Source - cpp]")
# Compatibility alias for callers that treated the former Save button as Export MD.
SAVE = EXPORT_MD
EXPORT_HEADER = "Export "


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
        elif key.name in ("text", "paste_text"):
            self.replace(self.column, self.column, key.text)

    def replace(self, start: int, stop: int, text: str) -> None:
        self.directory = self.directory[:start] + text + self.directory[stop:]
        self.column = start + len(text)

    def header(self) -> ControlRow:
        feedback = f"  {self.feedback}" if self.feedback else ""
        return ControlRow(EXPORT_HEADER, (EXPORT_MD, SAVE_CPP), fixed_text=feedback)

    def field(self, width: int, focused: bool = False):
        path_width = width - len(PATH_GUTTER)
        caret = cell_width(self.directory[:self.column])
        self.left = min(self.left, max(0, cell_width(self.directory) - path_width + 1))
        self.left = max(0, min(self.left, caret), caret - path_width + 1)
        gutter = Span(PATH_GUTTER, Style.GUTTER_ACTIVE if focused else Style.GUTTER_INACTIVE)
        text = fit_row((Span(self.directory),), path_width, self.left)
        return (gutter, *text), caret - self.left + len(PATH_GUTTER)

    def place_caret(self, column: int) -> None:
        if column < len(PATH_GUTTER):
            self.column = 0
            return
        target = self.left + column - len(PATH_GUTTER)
        cells = 0
        for index, character in enumerate(self.directory):
            cells += cell_width(character, cells)
            if cells > target:
                self.column = index
                return
        self.column = len(self.directory)
