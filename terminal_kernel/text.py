"""Measure and clip the ASCII display of styled text without using curses."""

from config.settings import TAB_WIDTH
from terminal_kernel.types import Row, Span, Style


def display_cells(text: str, start: int = 0):
    """Yield ASCII representations without modifying source or result text."""
    column = start
    for char in text:
        cells = " " * (TAB_WIDTH - column % TAB_WIDTH) if char == "\t" else ascii_character(char)
        yield cells
        column += len(cells)


def ascii_character(char: str) -> str:
    code = ord(char)
    if 32 <= code < 127:
        return char
    if code < 128:
        return f"\\x{code:02x}"
    if code <= 0xFFFF:
        return f"\\u{code:04x}"
    return f"\\U{code:08x}"


def cell_width(text: str, start: int = 0) -> int:
    if text.isascii() and (not text or text.isprintable()):
        return len(text)
    return sum(map(len, display_cells(text, start)))


def fit_row(spans: Row, width: int, left: int = 0, fill: Style = Style.NORMAL) -> Row:
    """Return the requested cell interval with ASCII text and styled padding."""
    result = []
    column = 0
    written = 0
    right = left + width
    for span in spans:
        if column >= right:
            break
        rendered, used, column = slice_span(span.text, column, left, right)
        if used:
            result.append(Span(rendered, span.style, span.dim))
            written += used
    if width > written:
        result.append(Span(" " * (width - written), fill))
    return tuple(result)


def slice_span(text: str, column: int, left: int, right: int):
    if text.isascii() and (not text or text.isprintable()):
        start = max(0, left - column)
        stop = min(len(text), right - column)
        rendered = text[start:stop]
        return rendered, len(rendered), column + len(text)
    parts = []
    used = 0
    for cells in display_cells(text, column):
        if column >= right:
            break
        rendered = cells[max(0, left - column):right - column]
        parts.append(rendered)
        used += len(rendered)
        column += len(cells)
    return "".join(parts), used, column
