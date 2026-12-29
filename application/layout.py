"""Calculate screen geometry for two responsive left/right pane pairs."""

from dataclasses import dataclass

from config.settings import (
    MIN_LINE_NUMBER_DIGITS, MIN_OUTPUT_HEIGHT, MIN_PANE_CONTENT_COLUMNS, MIN_PANE_CONTENT_LINES,
    MIN_TERMINAL_HEIGHT, MIN_TERMINAL_WIDTH, PATH_GUTTER, SOURCE_WIDTH_PERCENT,
)

@dataclass(frozen=True)
class Rect:
    row: int
    column: int
    width: int
    height: int

    def contains(self, row: int, column: int) -> bool:
        return (
            self.row <= row < self.row + self.height
            and self.column <= column < self.column + self.width
        )

    def inset_left(self, columns: int) -> "Rect":
        return Rect(self.row, self.column + columns, self.width - columns, self.height)


@dataclass(frozen=True)
class Layout:
    source: Rect
    assembly: Rect
    output: Rect
    includes: Rect
    export_header: int
    mirror_header: int
    export_field: int
    mirror_field: int
    export: Rect
    mirror: Rect
    source_gutter: int
    assembly_gutter: int
    output_gutter: int
    includes_gutter: int

    @property
    def source_text(self) -> Rect:
        return self.source.inset_left(self.source_gutter)

    @property
    def assembly_text(self) -> Rect:
        return self.assembly.inset_left(self.assembly_gutter)

    @property
    def output_text(self) -> Rect:
        return self.output.inset_left(self.output_gutter)

    @property
    def includes_text(self) -> Rect:
        return self.includes.inset_left(self.includes_gutter)

    @property
    def available_rows(self) -> int:
        return self.source.height + 1 + self.output.height + 2


@dataclass
class PaneSizing:
    """Persist the two user-adjustable boundaries across frame recompositions."""

    upper_rows: int | None = None
    left_width: int | None = None
    upper_percent: float | None = None
    left_percent: float | None = None

    def load_percentages(self, horizontal: float, vertical: float) -> None:
        self.upper_rows = self.left_width = None
        self.upper_percent = horizontal
        self.left_percent = vertical

    def percentages(self, available_rows: int, width: int) -> tuple[float, float]:
        horizontal = self.upper_percent
        vertical = self.left_percent
        if horizontal is None:
            rows = self.upper_rows if self.upper_rows is not None else (
                available_rows - max(MIN_OUTPUT_HEIGHT, available_rows // 3)
            )
            horizontal = rows / available_rows
        if vertical is None:
            columns = self.left_width if self.left_width is not None else width * SOURCE_WIDTH_PERCENT // 100
            vertical = columns / width
        return horizontal, vertical

    def resize_vertical(self, direction: str, available_rows: int) -> None:
        minimum_upper = 1 + MIN_PANE_CONTENT_LINES
        maximum_upper = available_rows - MIN_OUTPUT_HEIGHT
        if direction == "up_center":
            self.upper_rows = max(minimum_upper, min(maximum_upper, available_rows // 2))
            self.upper_percent = self.upper_rows / available_rows
            return
        if direction == "down_min":
            self.upper_rows = maximum_upper
            self.upper_percent = self.upper_rows / available_rows
            return
        if self.upper_percent is not None:
            current = round(available_rows * self.upper_percent)
        else:
            current = self.upper_rows if self.upper_rows is not None else available_rows - max(MIN_OUTPUT_HEIGHT, available_rows // 3)
        delta = -1 if direction == "up" else 1
        self.upper_rows = max(minimum_upper, min(maximum_upper, current + delta))
        self.upper_percent = self.upper_rows / available_rows

    def resize_horizontal(self, direction: str, width: int, minimum_left: int, minimum_right: int) -> None:
        if direction == "right_max":
            self.left_width = max(minimum_left, width - minimum_right)
            self.left_percent = self.left_width / width
            return
        if direction == "left_center":
            current = round(width * self.left_percent) if self.left_percent is not None else self.left_width
            center = width * SOURCE_WIDTH_PERCENT // 100
            if current is None or current > center:
                self.left_width = max(minimum_left, center)
                self.left_percent = self.left_width / width
            return
        if self.left_percent is not None:
            current = round(width * self.left_percent)
        else:
            current = self.left_width if self.left_width is not None else width * SOURCE_WIDTH_PERCENT // 100
        delta = -4 if direction == "left" else 4
        self.left_width = max(minimum_left, min(width - minimum_right, current + delta))
        self.left_percent = self.left_width / width


def minimum_pane_width(line_count: int) -> int:
    """Return the minimum width that leaves the gutter and eight text columns usable."""
    gutter = max(MIN_LINE_NUMBER_DIGITS, len(str(max(1, line_count)))) + 2
    return gutter + MIN_PANE_CONTENT_COLUMNS


def minimum_split_widths(source_lines: int, assembly_lines: int, output_lines: int, includes_lines: int) -> tuple[int, int]:
    """Calculate the minimum widths for the shared left and right pane columns."""
    left = max(minimum_pane_width(source_lines), minimum_pane_width(output_lines))
    right = max(minimum_pane_width(assembly_lines), minimum_pane_width(includes_lines))
    path_minimum = len(PATH_GUTTER) + MIN_PANE_CONTENT_COLUMNS
    return max(left, path_minimum), max(right, path_minimum)


def screen_layout(
    height: int,
    width: int,
    source_lines: int = 1,
    assembly_lines: int = 0,
    output_lines: int = 0,
    includes_lines: int = 0,
    sizing: PaneSizing | None = None,
) -> Layout | None:
    if height < MIN_TERMINAL_HEIGHT or width < MIN_TERMINAL_WIDTH:
        return None
    # Two menu rows, two export rows, and the shortcut bar.
    available = height - 5
    output_height = max(MIN_OUTPUT_HEIGHT, available // 3)
    split_height = available - output_height
    if sizing is not None and sizing.upper_percent is not None:
        split_height = round(available * sizing.upper_percent)
        split_height = max(2, min(available - MIN_OUTPUT_HEIGHT, split_height))
        output_height = available - split_height
    elif sizing is not None and sizing.upper_rows is not None:
        split_height = max(2, min(available - MIN_OUTPUT_HEIGHT, sizing.upper_rows))
        output_height = available - split_height
    minimum_left, minimum_right = minimum_split_widths(
        source_lines, assembly_lines, output_lines, includes_lines,
    )
    source_width = width * SOURCE_WIDTH_PERCENT // 100
    minimum_left = max(width * SOURCE_WIDTH_PERCENT // 100, minimum_left)
    if sizing is not None and sizing.left_percent is not None:
        source_width = round(width * sizing.left_percent)
    elif sizing is not None and sizing.left_width is not None:
        source_width = sizing.left_width
    source_width = max(minimum_left, min(width - minimum_right, source_width))
    assembly_width = width - source_width
    return Layout(
        Rect(3, 0, source_width, split_height - 1),
        Rect(3, source_width, assembly_width, split_height - 1),
        Rect(4 + split_height, 0, source_width, output_height - 2),
        Rect(4 + split_height, source_width, assembly_width, output_height - 2),
        height - 3, height - 3, height - 2, height - 2,
        Rect(height - 2, source_width, assembly_width, 1),
        Rect(height - 2, 0, source_width, 1),
        gutter_width(source_lines, source_width), gutter_width(assembly_lines, assembly_width),
        gutter_width(output_lines, source_width), gutter_width(includes_lines, assembly_width),
    )


def maximized_layout(
    height: int,
    width: int,
    pane: str,
    source_lines: int = 1,
    assembly_lines: int = 0,
    output_lines: int = 0,
    includes_lines: int = 0,
) -> Layout:
    """Build a transient layout containing only the requested pane.

    Maximization deliberately does not alter ``PaneSizing``.  The regular
    layout can therefore be reconstructed unchanged as soon as the mode ends.
    """
    zero = Rect(0, 0, 0, 0)
    body_row = 2 if pane in ("output", "includes") else 1
    body = Rect(body_row, 0, width, max(0, height - body_row))
    source = body if pane == "source" else zero
    assembly = body if pane == "assembly" else zero
    output = body if pane == "output" else zero
    includes = body if pane == "includes" else zero

    def selected_gutter(line_count: int) -> int:
        return gutter_width(line_count, width) if pane in ("source", "assembly", "output", "includes") else 0

    return Layout(
        source, assembly, output, includes,
        0, 0, 0, 0, zero, zero,
        selected_gutter(source_lines), selected_gutter(assembly_lines),
        selected_gutter(output_lines), selected_gutter(includes_lines),
    )


def gutter_width(line_count: int, pane_width: int) -> int:
    return min(pane_width - 1, max(MIN_LINE_NUMBER_DIGITS, len(str(line_count))) + 2)
