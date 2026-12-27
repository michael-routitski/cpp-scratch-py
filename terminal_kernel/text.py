"""Measure and clip styled text in terminal cells without using curses."""

from unicodedata import category, east_asian_width

from terminal_kernel.types import Row, Span, Style


def glyph_width(char: str) -> int:
    return 2 if east_asian_width(char) in ("W", "F") else 1


def display_glyphs(text: str, start: int = 0):
    """Yield visible glyphs and their widths, including safe control representations."""
    pending = ""
    width = 0
    column = start
    for char in text:
        kind = category(char)
        if kind in ("Mn", "Me") and pending:
            pending += char
            continue
        if pending:
            yield pending, width
            column += width
        if char == "\t":
            width = 4 - column % 4
            pending = " " * width
        elif kind in ("Cc", "Cf", "Cs"):
            pending = f"\\x{ord(char):02x}" if ord(char) <= 255 else f"\\u{ord(char):04x}"
            width = len(pending)
        elif kind in ("Mn", "Me"):
            pending, width = "◌" + char, 1
        else:
            pending, width = char, glyph_width(char)
    if pending:
        yield pending, width


def cell_width(text: str, start: int = 0) -> int:
    if text.isascii() and (not text or text.isprintable()):
        return len(text)
    return sum(width for _, width in display_glyphs(text, start))


def fit_row(spans: Row, width: int, left: int = 0, fill: Style = Style.NORMAL) -> Row:
    """Return the requested cell interval, padding or clipping complete glyphs."""
    result = []
    column = 0
    written = 0
    right = left + width
    for span in spans:
        if column >= right:
            break
        rendered, used, column = slice_span(span.text, column, left, right)
        if used:
            result.append(Span(rendered, span.style))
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
    for glyph, width in display_glyphs(text, column):
        if column >= right:
            break
        end = column + width
        overlap = max(0, min(right, end) - max(left, column))
        if overlap:
            parts.append(glyph if overlap == width else " " * overlap)
            used += overlap
        column = end
    return "".join(parts), used, column


def clip_header(text: str, width: int, style: Style) -> Row:
    if width > 0 and cell_width(text) > width:
        return (*fit_row((Span(text, style),), width - 1, fill=style), Span("…", style))
    return fit_row((Span(text, style),), width, fill=style)
