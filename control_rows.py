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
    prefix_style: Style = Style.NORMAL
    body_style: Style = Style.NORMAL


@dataclass(frozen=True)
class ControlHit:
    start: int
    stop: int
    action: str


def render_controls(row: ControlRow, width: int, focus: str | None) -> tuple[Row, tuple[ControlHit, ...]]:
    prefix_width = min(width, cell_width(row.prefix))
    prefix = fit_row((Span(row.prefix, row.prefix_style),), prefix_width)
    body_width = width - prefix_width
    spans = []
    controls = []
    column = 0
    for index, control in enumerate(row.controls):
        if index:
            spans.append(Span(row.separator, row.body_style))
            column += cell_width(row.separator, column)
        style = control_style(row.body_style, control.enabled, control.action == focus)
        spans.append(Span(control.label, style))
        end = column + cell_width(control.label, column)
        if control.enabled:
            controls.append(ControlHit(column, end, control.action))
        column = end
    if row.fixed_text:
        spans.append(Span(row.fixed_text, row.body_style))
    offset = focus_offset(controls, focus, body_width)
    visible = tuple(
        ControlHit(
            prefix_width + max(0, hit.start - offset),
            prefix_width + min(body_width, hit.stop - offset),
            hit.action,
        )
        for hit in controls if body_width > 0 and hit.stop > offset and hit.start < offset + body_width
    )
    return (*prefix, *fit_row(tuple(spans), body_width, offset, fill=row.body_style)), visible


def control_style(body: Style, enabled: bool, focused: bool) -> Style:
    if not enabled:
        return Style.HEADER_DISABLED if body == Style.HEADER else Style.DISABLED
    if focused:
        return Style.HEADER_FOCUS if body == Style.HEADER else Style.FOCUS
    return body


def focus_offset(controls: list[ControlHit], focus: str | None, width: int) -> int:
    hit = next((entry for entry in controls if entry.action == focus), None)
    if hit is None:
        return 0
    return max(0, min(hit.start, hit.stop - width))
