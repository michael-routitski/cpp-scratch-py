"""Prepare the source viewport, syntax styles, caret, and editor controls."""

from functools import lru_cache
from itertools import groupby

from code_editor.buffer import Position
from terminal_kernel.text import cell_width, fit_row
from terminal_kernel.types import Control, Cursor, Span, Style


def source_controls(editor, can_run: bool) -> tuple[Control, ...]:
    return (
        Control("run", "[Run]", can_run),
        Control("reset", "[Reset]"),
        Control("clear", "[Clear]"),
        Control("copy", "[Copy]"),
        Control("cut", "[Cut]"),
        Control("paste", "[Paste]", editor.copied_line is not None),
        Control("undo", "[Undo]", bool(editor.history.undo_stack)),
        Control("redo", "[Redo]", bool(editor.history.redo_stack)),
    )


def character_style(character: str) -> Style:
    if character in "()":
        return Style.PARENTHESIS
    if character in "{}":
        return Style.BRACE
    return Style.NORMAL


@lru_cache(maxsize=256)
def highlight_line(line: str):
    if line.lstrip().startswith("#"):
        return (Span(line, Style.DIRECTIVE),)
    return tuple(Span("".join(group), style) for style, group in groupby(line, character_style))


class EditorView:
    def __init__(self):
        self.top = self.left = 0
        self._key = None
        self._rows = ()

    def keep_caret_visible(self, lines, caret, width, height) -> int:
        line = lines[caret.row]
        column = cell_width(line[:caret.column])
        self.top = min(self.top, max(0, len(lines) - height))
        self.top = max(0, min(self.top, caret.row), caret.row - height + 1)
        self.left = min(self.left, max(0, cell_width(line) - width + 1))
        self.left = max(0, min(self.left, column), column - width + 1)
        return column

    def render(self, editor, width, height):
        lines, caret = editor.buffer.lines, editor.buffer.caret
        column = self.keep_caret_visible(lines, caret, width, height)
        key = editor.revision, self.top, self.left, width, height
        if key != self._key:
            self._rows = tuple(
                fit_row(highlight_line(lines[row]) if row < len(lines) else (), width, self.left)
                for row in range(self.top, self.top + height)
            )
            self._key = key
        return self._rows, Cursor(caret.row - self.top, column - self.left)

    def place_caret(self, editor, row: int, column: int) -> None:
        lines = editor.buffer.lines
        target_row = min(self.top + row, len(lines) - 1)
        if column < 0:
            editor.buffer.caret = Position(target_row)
            return
        text = lines[target_row]
        target_column = self.left + column
        cells = 0
        for index, character in enumerate(text):
            cells += cell_width(character, cells)
            if cells > target_column:
                editor.buffer.caret = Position(target_row, index)
                return
        editor.buffer.caret = Position(target_row, len(text))
