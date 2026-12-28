"""Calculate screen geometry for two responsive left/right pane pairs."""

from dataclasses import dataclass

from config.settings import (
    MIN_LINE_NUMBER_DIGITS, MIN_OUTPUT_HEIGHT, MIN_TERMINAL_HEIGHT, MIN_TERMINAL_WIDTH,
    SOURCE_WIDTH_PERCENT,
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


def screen_layout(
    height: int,
    width: int,
    source_lines: int = 1,
    assembly_lines: int = 0,
    output_lines: int = 0,
    includes_lines: int = 0,
) -> Layout | None:
    if height < MIN_TERMINAL_HEIGHT or width < MIN_TERMINAL_WIDTH:
        return None
    # Two menu rows, two export rows, and the shortcut bar.
    available = height - 5
    output_height = max(MIN_OUTPUT_HEIGHT, available // 3)
    split_height = available - output_height
    source_width = width * SOURCE_WIDTH_PERCENT // 100
    assembly_width = width - source_width
    return Layout(
        Rect(3, 0, source_width, split_height - 1),
        Rect(3, source_width, assembly_width, split_height - 1),
        Rect(4 + split_height, 0, source_width, output_height - 2),
        Rect(4 + split_height, source_width, assembly_width, output_height - 2),
        height - 3, height - 3, height - 2, height - 2,
        Rect(height - 2, 0, source_width, 1),
        Rect(height - 2, source_width, assembly_width, 1),
        gutter_width(source_lines, source_width), gutter_width(assembly_lines, assembly_width),
        gutter_width(output_lines, source_width), gutter_width(includes_lines, assembly_width),
    )


def gutter_width(line_count: int, pane_width: int) -> int:
    return min(pane_width - 1, max(MIN_LINE_NUMBER_DIGITS, len(str(line_count))) + 2)
