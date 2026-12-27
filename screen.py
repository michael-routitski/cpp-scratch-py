"""Compose all pane rows, focus targets and the cursor into a complete frame."""

from dataclasses import dataclass

from code_editor.view import EditorView
from control_rows import ControlRow, render_controls
from layout import Layout, Rect, screen_layout
from terminal_kernel.text import fit_row
from terminal_kernel.types import Cursor, Span, Style, TerminalFrame

SHORTCUTS = (
    "F5 Run | Alt+Tab/F6 Focus | F10/Ctrl+C Quit | Ctrl+Alt+X/C/V Cut/Copy/Paste | "
    "Tab Insert tab | F2 Indent | "
    "Alt+Shift+Tab/Shift+F6 Previous focus | "
    "Ctrl+Z Undo | Ctrl+Y Redo | Enter/Space Select | Enter Save path | "
    "Arrows/Home/End/PgUp/PgDn Navigate | Backspace/Del Delete text"
)
MENU_GROUPS = ("compiler", "options")
PANE_GROUPS = {
    "source_controls": ("source", "source_controls"),
    "save": ("save", "directory"),
}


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
        layout = screen_layout(height, width, len(editor.buffer.lines), len(assembly.lines))
        if layout is None:
            return resize_notice(height, width)
        rows = []
        hits = []
        for group, index in (("compiler", 0), ("options", 1)):
            rows.append(control_line(controls[group], group, index, width, router, hits))
        editor_cursor = self.split_panes(rows, hits, layout, editor, assembly, controls, router, running)
        cursor = None
        if router.focus == "source" and editor_cursor is not None:
            cursor = Cursor(layout.source_text.row + editor_cursor.row, layout.source_text.column + editor_cursor.column)

        rows.append(output.header(width, focused=router.focus == "output"))
        rows.append(output.status(width))
        rows.extend(output.rows(width, layout.output.height))
        hits.append(HitRegion(layout.output, "output"))
        rows.append(control_line(export.header(), "save", layout.export_header, width, router, hits))
        directory, caret = export.field(width, focused=router.focus in PANE_GROUPS["save"])
        rows.append(directory)
        hits.append(HitRegion(Rect(layout.export_field, 0, width, 1), "directory"))
        if router.focus == "directory":
            cursor = Cursor(layout.export_field, caret)
        rows.append(shortcut_bar(width))
        return Screen(TerminalFrame(height, width, tuple(rows), cursor), layout, tuple(hits))

    def split_panes(self, rows, hits, layout, editor, assembly, controls, router, running):
        source, right = layout.source, layout.assembly
        title = control_line(
            controls["source_controls"], "source_controls", source.row - 1, source.width, router, hits,
        )
        assembly_title = assembly.header(right.width, running, focused=router.focus == "assembly")
        rows.append((*title, *assembly_title))
        code, cursor = self.editor_view.render(editor, layout.source_text.width, source.height)
        machine_code = assembly.rows(layout.assembly_text.width, right.height)
        code = numbered_rows(
            code, self.editor_view.top, len(editor.buffer.lines), layout.source_gutter,
            focused=router.focus in PANE_GROUPS["source_controls"],
        )
        machine_code = numbered_rows(
            machine_code, assembly.top, len(assembly.lines), layout.assembly_gutter,
            focused=router.focus == "assembly",
        )
        rows.extend((*source_line, *assembly_line) for source_line, assembly_line in zip(code, machine_code))
        hits.extend((HitRegion(source, "source"), HitRegion(right, "assembly")))
        return cursor


def numbered_rows(rows, top: int, count: int, width: int, focused: bool):
    style = Style.GUTTER_ACTIVE if focused else Style.GUTTER_INACTIVE
    for number, row in enumerate(rows, top + 1):
        label = f" {number:>{width - 2}} " if number <= count else ""
        gutter = fit_row((Span(label, style),), width, fill=style)
        yield (*gutter, *row)


def shortcut_bar(width: int):
    return (Span(SHORTCUTS[:width].rstrip().removesuffix("|").rstrip().ljust(width), Style.STATUS_BAR),)


def control_line(row: ControlRow, group: str, index: int, width: int, router, hits):
    focus = router.active_control(group, row.controls) if router.focus == group else None
    if group in MENU_GROUPS:
        style = Style.MENU_ACTIVE if router.focus in MENU_GROUPS else Style.MENU_INACTIVE
        disabled = Style.MENU_DISABLED
    else:
        focused = router.focus in PANE_GROUPS[group]
        style = Style.HEADER_ACTIVE if focused else Style.HEADER_INACTIVE
        disabled = Style.HEADER_DISABLED_ACTIVE if focused else Style.HEADER_DISABLED_INACTIVE
    spans, controls = render_controls(row, width, focus, style, disabled)
    hits.extend(
        HitRegion(Rect(index, control.start, control.stop - control.start, 1), group, control.action)
        for control in controls
    )
    return spans


def resize_notice(height: int, width: int) -> Screen:
    rows = (fit_row((Span("Resize terminal to at least 40 x 12  (F10 quits)"),), width),)
    return Screen(TerminalFrame(height, width, rows[:height] + (fit_row((), width),) * max(0, height - 1)), None)
