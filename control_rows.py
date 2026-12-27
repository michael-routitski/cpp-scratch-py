"""Lay out actionable controls in single-line, horizontally clipped rows."""

from dataclasses import dataclass

from terminal_kernel.text import cell_width, fit_row
from terminal_kernel.types import Control, Row, Span, Style


@dataclass(frozen=True)
class ControlRow:
    prefix: str
    controls: tuple[Control, ...] = ()
    separator: str = " "
    fixed_text: str = ""


@dataclass(frozen=True)
class ControlHit:
    start: int
    stop: int
    action: str


def render_controls(row: ControlRow, width: int, focus: str | None) -> tuple[Row, tuple[ControlHit, ...]]:
    spans = [Span(row.prefix)]
    controls = []
    column = cell_width(row.prefix)
    for index, control in enumerate(row.controls):
        if index:
            spans.append(Span(row.separator))
            column += cell_width(row.separator, column)
        style = Style.NORMAL
        if not control.enabled:
            style = Style.DISABLED
        elif control.action == focus:
            style = Style.FOCUS
        spans.append(Span(control.label, style))
        end = column + cell_width(control.label, column)
        if control.enabled:
            controls.append(ControlHit(column, end, control.action))
        column = end
    if row.fixed_text:
        spans.append(Span(row.fixed_text))
    offset = focus_offset(controls, focus, width)
    visible = tuple(
        ControlHit(max(0, hit.start - offset), min(width, hit.stop - offset), hit.action)
        for hit in controls if hit.stop > offset and hit.start < offset + width
    )
    return fit_row(tuple(spans), width, offset), visible


def focus_offset(controls: list[ControlHit], focus: str | None, width: int) -> int:
    hit = next((entry for entry in controls if entry.action == focus), None)
    if hit is None:
        return 0
    return max(0, min(hit.start, hit.stop - width))
