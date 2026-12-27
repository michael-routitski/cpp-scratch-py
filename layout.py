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


@dataclass(frozen=True)
class Layout:
    source: Rect
    assembly: Rect
    output: Rect
    export_header: int
    export_field: int


def screen_layout(height: int, width: int) -> Layout | None:
    if height < 12 or width < 40:
        return None
    # Two menu rows, one top separator, two export rows, and two status rows.
    available = height - 7
    output_height = max(3, available // 3)
    split_height = available - output_height
    source_width = (width - 1) * 3 // 5
    return Layout(
        Rect(4, 0, source_width, split_height - 1),
        Rect(4, source_width + 1, width - source_width - 1, split_height - 1),
        Rect(5 + split_height, 0, width, output_height - 2),
        height - 4, height - 3,
    )
