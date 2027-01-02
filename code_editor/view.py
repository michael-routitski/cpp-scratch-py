"""Prepare the source viewport, syntax styles, caret, and editor controls."""

from code_editor.buffer import Position
from code_editor.highlight import (
    find_matching_bracket,
    highlight_error_suffix,
    highlight_line,
    highlight_matching_bracket,
    highlight_selection,
)
from terminal_kernel.text import cell_width, fit_row
from terminal_kernel.types import Control, Cursor, Span, Style
from application.viewport import fade_overflow
from result_display.errors import SourceErrorLocation


def source_controls(editor, can_run: bool, editable: bool = True, can_paste: bool = False) -> tuple[Control, ...]:
    return (
        Control("run", "[Run]", can_run),
        Control("reset", "[Reset]", editable),
        Control("clear", "[Clear]", editable),
        Control("copy", "[Copy]", editable and editor.has_selection),
        Control("cut", "[Cut]", editable and editor.has_selection),
        Control("paste", "[Paste]", editable and can_paste),
        Control("undo", "[Undo]", editable and bool(editor.history.undo_stack)),
        Control("redo", "[Redo]", editable and bool(editor.history.redo_stack)),
        Control("format", "[Format]", editable),
    )


class EditorView:
    def __init__(self):
        self.top = self.left = 0
        self._key = None
        self._rows = ()
        self._scroll_revision = None

    def keep_caret_visible(self, lines, caret, column: int, width: int, height: int) -> None:
        line = lines[caret.row]
        self.top = max(0, min(self.top, caret.row), caret.row - height + 1)
        self.left = min(self.left, max(0, cell_width(line) - width + 1))
        self.left = max(0, min(self.left, column), column - width + 1)

    def clamp_top(self, line_count: int, height: int) -> None:
        self.top = min(max(0, self.top), max(0, line_count - height))

    def scroll_lines(self, editor, lines: int, height: int) -> None:
        self.top += lines
        self.clamp_top(len(editor.buffer.lines), height)
        self._scroll_revision = editor.revision

    def resume_caret_tracking(self) -> None:
        self._scroll_revision = None

    def render(self, editor, width, height, error_location: SourceErrorLocation | None = None):
        lines, caret = editor.buffer.lines, editor.buffer.caret
        column = cell_width(lines[caret.row][:caret.column])
        self.clamp_top(len(lines), height)
        if self._scroll_revision != editor.revision:
            self.keep_caret_visible(lines, caret, column, width, height)
        matching = find_matching_bracket(lines, caret)
        key = editor.revision, editor.selection_range, self.top, self.left, width, height, error_location, matching
        if key != self._key:
            rows = tuple(
                fit_row(
                    self.render_line(lines, row, error_location, editor.selection_range, matching),
                    width, self.left,
                )
                for row in range(self.top, self.top + height)
            )
            self._rows = fade_overflow(rows, self.top, len(lines))
            self._key = key
        row, column = caret.row - self.top, column - self.left
        cursor = Cursor(row, column) if 0 <= row < height and 0 <= column < width else None
        return self._rows, cursor

    def render_line(self, lines, row, error_location, selection, matching=None):
        if row >= len(lines):
            return ()
        spans = highlight_line(lines[row])
        if error_location is not None and row == error_location.row:
            spans = highlight_error_suffix(spans, error_location.column)
        if selection is not None:
            start, end = selection
            if start.row <= row <= end.row:
                selected_start = start.column if row == start.row else 0
                selected_end = end.column if row == end.row else len(lines[row])
                if selected_start < selected_end:
                    spans = highlight_selection(spans, selected_start, selected_end)
        if matching is not None and row == matching.row:
            spans = highlight_matching_bracket(spans, matching.column)
        return spans

    def place_caret(self, editor, row: int, column: int) -> None:
        self.resume_caret_tracking()
        editor.clear_selection()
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
