"""Prepare the source viewport, syntax styles, caret, and editor controls."""

from functools import lru_cache
from itertools import groupby

from code_editor.buffer import Position
from terminal_kernel.text import cell_width, fit_row
from terminal_kernel.types import Control, Cursor, Span, Style
from application.viewport import fade_overflow
from result_display.errors import SourceErrorLocation


def source_controls(editor, can_run: bool, editable: bool = True) -> tuple[Control, ...]:
    return (
        Control("run", "[Run]", can_run),
        Control("reset", "[Reset]", editable),
        Control("clear", "[Clear]", editable),
        Control("copy", "[Copy]", editable and editor.has_selection),
        Control("cut", "[Cut]", editable and editor.has_selection),
        Control("paste", "[Paste]", editable and editor.copied_text is not None),
        Control("undo", "[Undo]", editable and bool(editor.history.undo_stack)),
        Control("redo", "[Redo]", editable and bool(editor.history.redo_stack)),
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


def highlight_error_suffix(spans, column: int):
    """Overlay the error background from a source character through the line end."""
    result = []
    offset = 0
    for span in spans:
        end = offset + len(span.text)
        if end <= column:
            result.append(span)
        elif offset >= column:
            result.append(Span(span.text, Style.ERROR_LINE))
        else:
            split = column - offset
            result.extend((Span(span.text[:split], span.style), Span(span.text[split:], Style.ERROR_LINE)))
        offset = end
    return tuple(span for span in result if span.text)


def highlight_selection(spans, start: int, end: int):
    """Apply the selection style to a character interval while preserving text."""
    result = []
    offset = 0
    for span in spans:
        span_end = offset + len(span.text)
        if span_end <= start or offset >= end:
            result.append(span)
        else:
            before = max(0, start - offset)
            selected_start = min(len(span.text), before)
            selected_end = min(len(span.text), max(0, end - offset))
            if selected_start:
                result.append(Span(span.text[:selected_start], span.style))
            if selected_end > selected_start:
                result.append(Span(span.text[selected_start:selected_end], Style.SELECTION))
            if selected_end < len(span.text):
                result.append(Span(span.text[selected_end:], span.style))
        offset = span_end
    return tuple(span for span in result if span.text)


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
        key = editor.revision, editor.selection_range, self.top, self.left, width, height, error_location
        if key != self._key:
            rows = tuple(
                fit_row(
                    self.render_line(lines, row, error_location, editor.selection_range),
                    width, self.left,
                )
                for row in range(self.top, self.top + height)
            )
            self._rows = fade_overflow(rows, self.top, len(lines))
            self._key = key
        row, column = caret.row - self.top, column - self.left
        cursor = Cursor(row, column) if 0 <= row < height and 0 <= column < width else None
        return self._rows, cursor

    def render_line(self, lines, row, error_location, selection):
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
