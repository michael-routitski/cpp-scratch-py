"""Calculate screen and pane geometry with a responsive source/assembly split."""

from dataclasses import dataclass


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
    export_header: int
    export_field: int
    source_gutter: int
    assembly_gutter: int

    @property
    def source_text(self) -> Rect:
        return self.source.inset_left(self.source_gutter)

    @property
    def assembly_text(self) -> Rect:
        return self.assembly.inset_left(self.assembly_gutter)


def screen_layout(height: int, width: int, source_lines: int = 1, assembly_lines: int = 0) -> Layout | None:
    if height < 12 or width < 40:
        return None
    # Two menu rows, one top separator, two export rows, and two status rows.
    available = height - 7
    output_height = max(3, available // 3)
    split_height = available - output_height
    source_width = width * 3 // 5
    assembly_width = width - source_width
    return Layout(
        Rect(4, 0, source_width, split_height - 1),
        Rect(4, source_width, assembly_width, split_height - 1),
        Rect(5 + split_height, 0, width, output_height - 2),
        height - 4, height - 3,
        gutter_width(source_lines, source_width), gutter_width(assembly_lines, assembly_width),
    )


def gutter_width(line_count: int, pane_width: int) -> int:
    return min(pane_width - 1, max(2, len(str(line_count))) + 2)
