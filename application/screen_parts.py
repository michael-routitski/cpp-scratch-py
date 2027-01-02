"""Render shared pane headers, gutters, controls and hit regions."""

from dataclasses import dataclass
from application.control_rows import ControlRow, render_controls
from application.layout import Rect
from application.viewport import overflow_level
from config.settings import SHORTCUTS
from terminal_kernel.text import fit_row
from terminal_kernel.types import Span, Style

SOURCE_ACTIVE_CONTROL_STYLES = {
    "run": Style.RUN_ACTIVE,
    "reset": Style.RESET_ACTIVE,
    "clear": Style.CLEAR_ACTIVE,
}
PANE_GROUPS = {
    "source_controls": ("source", "source_controls"),
    "tools_controls": ("tools", "tools_controls", "bitcalc_expression", "bitcalc_decimal"),
    "save": ("save", "directory"),
    "mirror": ("mirror", "mirror_path"),
}
@dataclass(frozen=True)
class HitRegion:
    rect: Rect
    group: str
    action: str | None = None

def numbered_rows(
    rows, top: int, count: int, width: int, focused: bool, *,
    first_numbered_row: int = 0, number_count: int | None = None,
    row_backgrounds=None,
):
    style = Style.GUTTER_ACTIVE if focused else Style.GUTTER_INACTIVE
    row_backgrounds = row_backgrounds or {}
    visible = len(rows)
    numbered_count = count if number_count is None else number_count
    for index, row in enumerate(rows):
        logical_row = top + index
        row_style = row_backgrounds.get(logical_row, style)
        line_number = logical_row - first_numbered_row + 1
        label = f" {line_number:>{width - 2}} " if 1 <= line_number <= numbered_count else ""
        tone = 0 if logical_row in row_backgrounds else overflow_level(index, visible, top, count)
        gutter = fit_row((Span(label, row_style, tone),), width, fill=row_style)
        yield (*gutter, *row)
def resize_header(title: str, width: int, focused: bool, margin: int, buttons: str):
    """Render two bold one-cell resize controls over a pane's line-number gutter."""
    header_style = Style.HEADER_ACTIVE if focused else Style.HEADER_INACTIVE
    button_style = Style.RESIZE_BUTTON_ACTIVE if focused else Style.RESIZE_BUTTON_INACTIVE
    gutter_padding = max(0, margin - len(buttons))
    return fit_row(
        (
            Span(buttons, button_style),
            Span(" " * gutter_padding, header_style),
            Span(title, header_style),
        ),
        width,
        fill=header_style,
    )
def simple_header(title: str, margin: int, width: int):
    style = Style.HEADER_ACTIVE
    return fit_row((Span(" " * margin, style), Span(title, style)), width, fill=style)
def maximize_header(row, width: int, focused: bool, maximized: bool):
    """Overlay the right-aligned maximize toggle without shifting pane controls."""
    style = Style.HEADER_ACTIVE if focused else Style.HEADER_INACTIVE
    button = "[X]" if maximized else "[M]"
    return (*fit_row(row, max(0, width - 4)), Span(button, style), Span(" ", style))
def footer_mode_bar(width: int, row_index: int, compiler_row: ControlRow, router, mode: str, application_path: str, hits):
    """Render the fixed-background modal footer and its compiler controls."""
    if mode == "options":
        focus = router.active_control("compiler", compiler_row.controls) if router.focus == "compiler" else None
        spans, controls = render_controls(
            compiler_row, width, focus, Style.HEADER_INACTIVE, Style.HEADER_INACTIVE,
        )
        hits.extend(
            HitRegion(Rect(row_index, control.start, control.stop - control.start, 1), "compiler", control.action)
            for control in controls
        )
        return spans
    if mode == "info":
        text = f"Application path: {application_path}"
    else:
        text = SHORTCUTS
    return fit_row((Span(text, Style.HEADER_INACTIVE),), width, fill=Style.HEADER_INACTIVE)
def control_line(
    row: ControlRow, group: str, index: int, width: int, router, hits, *,
    column=0, margin=0, active_styles=None, resize_buttons=None,
):
    focus = router.active_control(group, row.controls) if router.focus == group else None
    focused = False
    focused = router.focus in PANE_GROUPS[group]
    style = Style.HEADER_ACTIVE if focused else Style.HEADER_INACTIVE
    disabled = Style.HEADER_DISABLED_ACTIVE if focused else Style.HEADER_INACTIVE
    styles = active_styles if focused and active_styles else None
    spans, controls = render_controls(row, width - margin, focus, style, disabled, styles)
    hits.extend(
        HitRegion(Rect(index, column + margin + control.start, control.stop - control.start, 1), group, control.action)
        for control in controls
    )
    line = (Span(" " * margin, style), *spans) if margin else spans
    if resize_buttons is not None:
        button_style = Style.RESIZE_BUTTON_ACTIVE if focused else Style.RESIZE_BUTTON_INACTIVE
        line = (Span(resize_buttons, button_style), *line[1:])
    return line
