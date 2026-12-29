"""Share independent, cached scrolling behavior between read-only text panes."""

from terminal_kernel.text import cell_width, fit_row
from terminal_kernel.types import Row, Span, Style


def fade_overflow(rows: tuple[Row, ...], top: int, count: int) -> tuple[Row, ...]:
    """Apply two shades to the text nearest each edge that hides more lines."""
    faded = list(rows)
    height = len(rows)
    if top + height < count:
        fade_edge(faded, height - 1, height - 2)
    if top > 0:
        fade_edge(faded, 0, 1)
    return tuple(faded)


def fade_edge(rows: list[Row], edge: int, neighbor: int) -> None:
    if 0 <= neighbor < len(rows):
        rows[neighbor] = tuple(
            span if span.style == Style.OVERFLOW_STRONG else Span(span.text, Style.OVERFLOW_SOFT)
            for span in rows[neighbor]
        )
    if 0 <= edge < len(rows):
        rows[edge] = tuple(Span(span.text, Style.OVERFLOW_STRONG) for span in rows[edge])


class TextViewport:
    def __init__(self):
        self.lines: tuple[str, ...] = ()
        self.top = self.left = self.longest = 0
        self._cache_key = None
        self._rows = ()

    def replace(self, lines: tuple[str, ...]) -> None:
        # A final empty entry records the last line's terminating newline.
        self.lines = lines[:-1] if lines and lines[-1] == "" else lines
        self.top = self.left = 0
        self.longest = max(map(cell_width, self.lines), default=0)
        self._cache_key = None

    def clamp(self, width: int, height: int) -> None:
        self.top = min(max(0, self.top), max(0, len(self.lines) - height))
        self.left = min(max(0, self.left), max(0, self.longest - width))

    def scroll(self, key: str, width: int, height: int) -> None:
        if key == "home":
            self.top = 0
        elif key == "end":
            self.top = len(self.lines)
        else:
            vertical = {"up": -1, "down": 1, "page_up": -height, "page_down": height}
            horizontal = {"left": -1, "right": 1}
            self.top += vertical.get(key, 0)
            self.left += horizontal.get(key, 0)
        self.clamp(width, height)

    def scroll_lines(self, lines: int, width: int, height: int) -> None:
        self.top += lines
        self.clamp(width, height)

    def rows(self, width: int, height: int):
        self.clamp(width, height)
        key = width, height, self.top, self.left
        if key != self._cache_key:
            rows = tuple(
                fit_row(self.line_spans(self.lines[index]) if index < len(self.lines) else (), width, self.left)
                for index in range(self.top, self.top + height)
            )
            self._rows = fade_overflow(rows, self.top, len(self.lines))
            self._cache_key = key
        return self._rows

    def line_spans(self, line: str) -> Row:
        return (Span(line, Style.CONTENT),)
