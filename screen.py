"""Compose all pane rows, focus targets and the cursor into a complete frame."""

from dataclasses import dataclass

from code_editor.view import EditorView
from control_rows import ControlRow, render_controls
from layout import Layout, Rect, screen_layout
from terminal_kernel.text import fit_row
from terminal_kernel.types import Cursor, Span, Style, TerminalFrame


@dataclass(frozen=True)
class HitRegion:
    rect: Rect
    group: str
    action: str | None = None


@dataclass(frozen=True)
class Screen:
    frame: TerminalFrame
    layout: Layout | None
    hits: tuple[HitRegion, ...] = ()


class FrameComposer:
    def __init__(self):
        self.editor_view = EditorView()

    def compose(self, height, width, editor, assembly, output, export, controls, router, running):
        layout = screen_layout(height, width)
        if layout is None:
            return resize_notice(height, width)
        rows = []
        hits = []
        for group, index in (("compiler", 0), ("options", 1)):
            rows.append(control_line(controls[group], group, index, width, router, hits))
        editor_cursor = self.split_panes(rows, hits, layout, editor, assembly, controls, router, running)
        cursor = None
        if router.focus == "source":
            cursor = Cursor(layout.source.row + editor_cursor.row, editor_cursor.column)

        rows.append(output.header(width))
        status = output.status(width)
        rows.append(focus_padding(status) if router.focus == "output" else status)
        rows.extend(output.rows(width, layout.output.height))
        hits.append(HitRegion(layout.output, "output"))
        rows.append(control_line(export.header(width), "save", layout.export_header, width, router, hits))
        # Curses may treat drawing the last cell as a request to scroll.
        directory, caret = export.field(width - 1)
        rows.append((*directory, Span(" ")))
        hits.append(HitRegion(Rect(layout.export_field, 0, width - 1, 1), "directory"))
        if router.focus == "directory":
            cursor = Cursor(layout.export_field, caret)
        return Screen(TerminalFrame(height, width, tuple(rows), cursor), layout, tuple(hits))

    def split_panes(self, rows, hits, layout, editor, assembly, controls, router, running):
        source, right = layout.source, layout.assembly
        title = control_line(controls["history"], "history", 2, source.width, router, hits)
        divider = Span("│")
        assembly_title = assembly.header(right.width, running)
        if router.focus == "assembly":
            assembly_title = focus_padding(assembly_title)
        rows.append((*title, divider, *assembly_title))
        code, cursor = self.editor_view.render(editor, source.width, source.height)
        machine_code = assembly.rows(right.width, right.height)
        rows.extend((*left, divider, *right) for left, right in zip(code, machine_code))
        hits.extend((HitRegion(source, "source"), HitRegion(right, "assembly")))
        return cursor


def focus_padding(row):
    return (*row[:-1], Span(row[-1].text, Style.FOCUS))


def control_line(row: ControlRow, group: str, index: int, width: int, router, hits):
    focus = router.active_control(group, row.controls) if router.focus == group else None
    spans, controls = render_controls(row, width, focus)
    hits.extend(
        HitRegion(Rect(index, control.start, control.stop - control.start, 1), group, control.action)
        for control in controls
    )
    if group == "history" and router.focus == "source":
        # The source editor shows focus on its title and via the visible caret.
        spans = (Span(spans[0].text, Style.FOCUS), *spans[1:])
    return spans


def resize_notice(height: int, width: int) -> Screen:
    rows = (fit_row((Span("Resize terminal to at least 40 × 12  (F10 quits)"),), width),)
    return Screen(TerminalFrame(height, width, rows[:height] + (fit_row((), width),) * max(0, height - 1)), None)
