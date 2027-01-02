"""Manage the mirror path, connection state, and external-file polling."""

from pathlib import Path

from application.control_rows import ControlRow
from config.settings import PATH_GUTTER
from terminal_kernel.text import cell_width, fit_row
from terminal_kernel.types import Control, Span, Style

CONNECT = Control("connect", "[Connect]")
DISCONNECT = Control("disconnect", "[Disconnect]", False)
MIRROR_HEADER = "Mirror "


class MirrorView:
    def __init__(self):
        self.path = ""
        self.column = self.left = 0
        self.feedback = ""
        self.target: Path | None = None
        self.stamp = None
        self.connected = False

    def key(self, key) -> None:
        if self.connected:
            return
        if key.name == "left":
            self.column = max(0, self.column - 1)
        elif key.name == "right":
            self.column = min(len(self.path), self.column + 1)
        elif key.name == "home":
            self.column = 0
        elif key.name == "end":
            self.column = len(self.path)
        elif key.name == "backspace" and self.column:
            self.replace(self.column - 1, self.column, "")
        elif key.name == "delete":
            self.replace(self.column, self.column + 1, "")
        elif key.name in ("text", "paste_text"):
            self.replace(self.column, self.column, key.text)

    def replace(self, start: int, stop: int, text: str) -> None:
        self.path = self.path[:start] + text + self.path[stop:]
        self.column = start + len(text)

    def header(self, focused: bool = False) -> ControlRow:
        controls = (
            Control("connect", "[Connect]", bool(self.path) and not self.connected),
            Control("disconnect", "[Disconnect]", self.connected),
        )
        fixed_text = "  Mirror Enabled" if self.connected else (f"  {self.feedback}" if self.feedback else "")
        if self.connected:
            fixed_style = Style.MIRROR_ENABLED if focused else Style.HEADER_INACTIVE
        elif self.feedback:
            fixed_style = Style.ERROR
        else:
            fixed_style = None
        return ControlRow(MIRROR_HEADER, controls, fixed_text=fixed_text, fixed_style=fixed_style)

    def field(self, width: int, focused: bool = False):
        path_width = max(0, width - len(PATH_GUTTER))
        caret = cell_width(self.path[:self.column])
        self.left = min(self.left, max(0, cell_width(self.path) - path_width + 1))
        self.left = max(0, min(self.left, caret), caret - path_width + 1)
        gutter_style = Style.GUTTER_ACTIVE if focused else Style.GUTTER_INACTIVE
        gutter = Span(PATH_GUTTER, gutter_style)
        text = fit_row((Span(self.path),), path_width, self.left)
        return (gutter, *text), caret - self.left + len(PATH_GUTTER)

    def place_caret(self, column: int) -> None:
        if self.connected:
            return
        if column < len(PATH_GUTTER):
            self.column = 0
            return
        target = self.left + column - len(PATH_GUTTER)
        cells = 0
        for index, character in enumerate(self.path):
            cells += cell_width(character, cells)
            if cells > target:
                self.column = index
                return
        self.column = len(self.path)

    def connect(self, files, base: Path, editor) -> bool:
        try:
            target = files.resolve_file(self.path, base)
            text = files.read_text(target)
            stamp = files.file_stamp(target)
        except (OSError, RuntimeError, UnicodeError, ValueError) as error:
            self.feedback = str(error)
            return False
        editor.replace_external(text)
        self.target, self.stamp, self.connected, self.feedback = target, stamp, True, ""
        return True

    def disconnect(self) -> None:
        self.path = ""
        self.column = self.left = 0
        self.target = self.stamp = None
        self.connected = False
        self.feedback = ""

    def poll(self, files, editor) -> bool:
        if not self.connected or self.target is None:
            return False
        try:
            stamp = files.file_stamp(self.target)
            if stamp == self.stamp:
                return False
            text = files.read_text(self.target)
        except (OSError, RuntimeError, UnicodeError, ValueError) as error:
            self.feedback = str(error)
            return True
        self.stamp = stamp
        self.feedback = ""
        return editor.replace_external(text) or True
