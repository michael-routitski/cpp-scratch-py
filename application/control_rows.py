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
    fixed_style: Style | None = None
    separators_after: tuple[str, ...] = ()


@dataclass(frozen=True)
class ControlHit:
    start: int
    stop: int
    action: str


def render_controls(
    row: ControlRow, width: int, focus: str | None, style: Style, disabled_style: Style,
    active_styles: dict[str, Style] | None = None,
) -> tuple[Row, tuple[ControlHit, ...]]:
    prefix_width = min(width, cell_width(row.prefix))
    prefix = fit_row((Span(row.prefix, style),), prefix_width)
    body_width = width - prefix_width
    spans = []
    controls = []
    column = 0
    previous = None
    for index, control in enumerate(row.controls):
        if index:
            separator = " | " if previous in row.separators_after else row.separator
            spans.append(Span(separator, style))
            column += cell_width(separator, column)
        label = focused_label(control.label) if control.action == focus else control.label
        control_style = active_styles.get(control.action, style) if active_styles else style
        spans.append(Span(label, control_style if control.enabled else disabled_style))
        end = column + cell_width(control.label, column)
        if control.enabled:
            controls.append(ControlHit(column, end, control.action))
        column = end
        previous = control.action
    if row.fixed_text:
        spans.append(Span(row.fixed_text, row.fixed_style or style))
    offset = focus_offset(controls, focus, body_width)
    visible = tuple(
        ControlHit(
            prefix_width + max(0, hit.start - offset),
            prefix_width + min(body_width, hit.stop - offset),
            hit.action,
        )
        for hit in controls if body_width > 0 and hit.stop > offset and hit.start < offset + body_width
    )
    return (*prefix, *fit_row(tuple(spans), body_width, offset, fill=style)), visible


def focused_label(label: str) -> str:
    """Mark the keyboard target without changing its width or emphasis."""
    return label.replace("[", "<", 1).replace("]", ">", 1)


def focus_offset(controls: list[ControlHit], focus: str | None, width: int) -> int:
    hit = next((entry for entry in controls if entry.action == focus), None)
    if hit is None:
        return 0
    return max(0, min(hit.start, hit.stop - width))
