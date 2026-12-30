"""Share independent, cached scrolling behavior between read-only text panes."""

from config.settings import OVERFLOW_DIM_SOFT, OVERFLOW_DIM_STRONG
from terminal_kernel.text import cell_width, fit_row
from terminal_kernel.types import Row, Span, Style


def fade_overflow(rows: tuple[Row, ...], top: int, count: int) -> tuple[Row, ...]:
    """Apply two tones without replacing the spans' syntax colors."""
    faded = list(rows)
    height = len(rows)
    if top + height < count:
        fade_edge(faded, height - 1, height - 2)
    if top > 0:
        fade_edge(faded, 0, 1)
    return tuple(faded)


def fade_edge(rows: list[Row], edge: int, neighbor: int) -> None:
    if 0 <= neighbor < len(rows):
        rows[neighbor] = dim_row(rows[neighbor], OVERFLOW_DIM_SOFT)
    if 0 <= edge < len(rows):
        rows[edge] = dim_row(rows[edge], OVERFLOW_DIM_STRONG)


def dim_row(row: Row, level: int) -> Row:
    """Keep each span's semantic color while retaining the strongest tone."""
    return tuple(Span(span.text, span.style, max(span.dim, level)) for span in row)


def overflow_level(index: int, visible: int, top: int, count: int) -> int:
    """Return the body/gutter tone for a visible row at either hidden edge."""
    level = 0
    if top > 0:
        if index == 0:
            level = OVERFLOW_DIM_STRONG
        elif index == 1:
            level = OVERFLOW_DIM_SOFT
    if top + visible < count:
        if index == visible - 1:
            level = max(level, OVERFLOW_DIM_STRONG)
        elif index == visible - 2:
            level = max(level, OVERFLOW_DIM_SOFT)
    return level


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
                fit_row(self.line_spans_at(index) if index < len(self.lines) else (), width, self.left)
                for index in range(self.top, self.top + height)
            )
            self._rows = fade_overflow(rows, self.top, len(self.lines))
            self._cache_key = key
        return self._rows

    def line_spans(self, line: str) -> Row:
        return (Span(line, Style.CONTENT),)

    def line_spans_at(self, index: int) -> Row:
        return self.line_spans(self.lines[index])
