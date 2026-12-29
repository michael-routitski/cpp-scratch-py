"""Compose all pane rows, focus targets and the cursor into a complete frame."""
from dataclasses import dataclass
from code_editor.view import EditorView
from config.settings import MIN_TERMINAL_HEIGHT, MIN_TERMINAL_WIDTH, PATH_GUTTER, SHORTCUTS
from application.control_rows import ControlRow, render_controls
from application.layout import Layout, Rect, PaneSizing, maximized_layout, screen_layout
from terminal_kernel.text import fit_row
from terminal_kernel.types import Cursor, Span, Style, TerminalFrame
MENU_GROUPS = ("compiler", "options")
SOURCE_ACTIVE_CONTROL_STYLES = {
    "run": Style.RUN_ACTIVE,
    "reset": Style.RESET_ACTIVE,
    "clear": Style.CLEAR_ACTIVE,
}
PANE_GROUPS = {
    "source_controls": ("source", "source_controls"),
    "includes_filters": ("includes", "includes_filters"),
    "save": ("save", "directory"),
    "mirror": ("mirror", "mirror_path"),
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
    maximized: str | None = None
class FrameComposer:
    def __init__(self):
        self.editor_view = EditorView()
    def compose(
        self, height, width, editor, assembly, output, includes, export, mirror,
        controls, router, running, sizing: PaneSizing | None = None,
        maximized: str | None = None, footer_mode: str = "options", application_path: str = "",
    ):
        if maximized in ("source", "assembly", "output", "includes"):
            return self.compose_maximized(
                height, width, editor, assembly, output, includes, controls, router,
                running, maximized,
            )
        layout = screen_layout(
            height, width, len(editor.buffer.lines), len(assembly.lines),
            len(output.lines), len(includes.entries),
            sizing,
        )
        if layout is None:
            return resize_notice(height, width)
        rows = []
        hits = []
        editor_cursor = self.split_panes(
            rows, hits, layout, editor, assembly, output, controls, router, running,
        )
        cursor = None
        if router.focus == "source" and editor_cursor is not None:
            cursor = Cursor(layout.source_text.row + editor_cursor.row, layout.source_text.column + editor_cursor.column)
        self.lower_panes(rows, hits, layout, output, includes, controls, router)
        self.footer_panes(rows, hits, layout, export, mirror, controls, router)
        if router.focus == "directory":
            _, caret = export.field(layout.export.width, focused=True)
            cursor = Cursor(layout.export_field, layout.export.column + caret)
        elif router.focus == "mirror_path":
            _, caret = mirror.field(layout.mirror.width, focused=True)
            cursor = Cursor(layout.mirror_field, layout.mirror.column + caret)
        rows.append(footer_mode_bar(
            width, layout.mirror_header + 2, controls["compiler"], router, footer_mode,
            application_path, hits,
        ))
        return Screen(TerminalFrame(height, width, tuple(rows), cursor), layout, tuple(hits))
    def compose_maximized(
        self, height, width, editor, assembly, output, includes, controls, router,
        running, pane,
    ):
        layout = maximized_layout(
            height, width, pane, len(editor.buffer.lines), len(assembly.lines),
            len(output.lines), len(includes.entries),
        )
        rows, hits = [], []
        cursor = None
        if pane == "source":
            title = control_line(
                controls["source_controls"], "source_controls", 0, width, router, hits,
                margin=layout.source_gutter, active_styles=SOURCE_ACTIVE_CONTROL_STYLES,
            )
            rows.append(maximize_header(title, width, True, True))
            error_location = output.error_location if output.error_location and editor.buffer.text == output.source else None
            code, editor_cursor = self.editor_view.render(
                editor, layout.source_text.width, layout.source.height, error_location,
            )
            rows.extend(numbered_rows(
                code, self.editor_view.top, len(editor.buffer.lines), layout.source_gutter, True,
            ))
            hits.append(HitRegion(layout.source, "source"))
            if editor_cursor is not None and router.focus == "source":
                cursor = Cursor(layout.source_text.row + editor_cursor.row, layout.source_text.column + editor_cursor.column)
        elif pane == "assembly":
            rows.append(maximize_header(simple_header(assembly.header_title(running), layout.assembly_gutter, width), width, True, True))
            machine_code = assembly.rows(layout.assembly_text.width, layout.assembly.height)
            rows.extend(numbered_rows(
                machine_code, assembly.top, len(assembly.lines), layout.assembly_gutter, True,
            ))
            hits.append(HitRegion(layout.assembly, "assembly"))
        elif pane == "output":
            rows.append(maximize_header(output.header(width, focused=True, margin=layout.output_gutter), width, True, True))
            rows.append(output.status(width, margin=layout.output_gutter, focused=True))
            results = output.rows(layout.output_text.width, layout.output.height)
            rows.extend(numbered_rows(
                results, output.top, len(output.lines), layout.output_gutter, True,
            ))
            hits.append(HitRegion(layout.output, "output"))
        else:
            rows.append(maximize_header(simple_header("Includes", layout.includes_gutter, width), width, True, True))
            filters = control_line(
                controls["includes_filters"], "includes_filters", 1, width, router, hits,
                margin=layout.includes_gutter,
            )
            rows.append(filters)
            references = includes.rows(layout.includes_text.width, layout.includes.height, True)
            rows.extend(numbered_rows(
                references, includes.top, len(includes.entries), layout.includes_gutter, True,
            ))
            hits.extend(
                HitRegion(Rect(layout.includes.row + index, 0, width, 1), "includes", f"include:{name}")
                for index, name in enumerate(includes.visible_names(layout.includes.height))
            )
            hits.append(HitRegion(layout.includes, "includes"))
        hits.append(HitRegion(Rect(0, width - 4, 3, 1), pane, f"maximize_{pane}"))
        frame = TerminalFrame(height, width, tuple(rows[:height]), cursor)
        return Screen(frame, layout, tuple(hits), pane)
    def split_panes(self, rows, hits, layout, editor, assembly, output, controls, router, running):
        source, right = layout.source, layout.assembly
        title = control_line(
            controls["source_controls"], "source_controls", source.row - 1, source.width, router, hits,
            margin=layout.source_gutter,
            active_styles=SOURCE_ACTIVE_CONTROL_STYLES,
        )
        title = maximize_header(title, source.width, router.focus in PANE_GROUPS["source_controls"], False)
        assembly_title = resize_header(
            assembly.header_title(running) if right.width >= 20 else "Assembly",
            right.width, router.focus == "assembly", layout.assembly_gutter, "< >",
        )
        assembly_title = maximize_header(assembly_title, right.width, router.focus == "assembly", False)
        rows.append((*title, *assembly_title))
        error_location = None
        if output.error_location is not None and editor.buffer.text == output.source:
            error_location = output.error_location
        code, cursor = self.editor_view.render(
            editor, layout.source_text.width, source.height, error_location,
        )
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
        hits.extend((
            HitRegion(Rect(right.row - 1, right.column, 1, 1), "assembly", "resize_ctrl_left"),
            HitRegion(Rect(right.row - 1, right.column + 2, 1, 1), "assembly", "resize_ctrl_right"),
        ))
        hits.extend((
            HitRegion(Rect(source.row - 1, source.column + source.width - 4, 3, 1), "source", "maximize_source"),
            HitRegion(Rect(right.row - 1, right.column + right.width - 4, 3, 1), "assembly", "maximize_assembly"),
        ))
        hits.extend((HitRegion(source, "source"), HitRegion(right, "assembly")))
        return cursor
    def lower_panes(self, rows, hits, layout, output, includes, controls, router):
        left, right = layout.output, layout.includes
        output_focused = router.focus == "output"
        includes_focused = router.focus in PANE_GROUPS["includes_filters"]
        output_title = output.header(left.width, focused=output_focused, margin=layout.output_gutter)
        includes_title = resize_header(
            "Includes", right.width, includes_focused, layout.includes_gutter, "^ v",
        )
        output_title = maximize_header(output_title, left.width, output_focused, False)
        includes_title = maximize_header(includes_title, right.width, includes_focused, False)
        filters = control_line(
            controls["includes_filters"], "includes_filters", right.row - 1, right.width, router, hits,
            column=right.column, margin=layout.includes_gutter,
        )
        rows.append((*output_title, *includes_title))
        rows.append((
            *output.status(left.width, margin=layout.output_gutter, focused=output_focused), *filters,
        ))
        results = numbered_rows(
            output.rows(layout.output_text.width, left.height), output.top, len(output.lines),
            layout.output_gutter, output_focused,
        )
        references = numbered_rows(
            includes.rows(layout.includes_text.width, right.height, includes_focused), includes.top,
            len(includes.entries), layout.includes_gutter, includes_focused,
        )
        rows.extend((*result, *reference) for result, reference in zip(results, references))
        hits.append(HitRegion(left, "output"))
        hits.extend(
            HitRegion(Rect(right.row + index, right.column, right.width, 1), "includes", f"include:{name}")
            for index, name in enumerate(includes.visible_names(right.height))
        )
        hits.extend((
            HitRegion(Rect(right.row - 2, right.column, 1, 1), "includes", "resize_ctrl_up"),
            HitRegion(Rect(right.row - 2, right.column + 2, 1, 1), "includes", "resize_ctrl_down"),
        ))
        hits.extend((
            HitRegion(Rect(left.row - 2, left.column + left.width - 4, 3, 1), "output", "maximize_output"),
            HitRegion(Rect(right.row - 2, right.column + right.width - 4, 3, 1), "includes", "maximize_includes"),
        ))
        hits.append(HitRegion(right, "includes"))
    def footer_panes(self, rows, hits, layout, export, mirror, controls, router):
        left, right = layout.mirror, layout.export
        rows.append((
            *control_line(
                mirror.header(router.focus in PANE_GROUPS["mirror"]), "mirror", layout.mirror_header,
                left.width, router, hits, column=left.column, margin=len(PATH_GUTTER),
            ),
            *control_line(
                export.header(), "save", layout.export_header, right.width, router, hits,
                column=right.column, margin=len(PATH_GUTTER),
            ),
        ))
        mirror_row, _ = mirror.field(left.width, focused=router.focus in PANE_GROUPS["mirror"])
        export_row, _ = export.field(right.width, focused=router.focus in PANE_GROUPS["save"])
        rows.append((*mirror_row, *export_row))
        hits.append(HitRegion(left, "mirror_path"))
        hits.append(HitRegion(right, "directory"))
def numbered_rows(rows, top: int, count: int, width: int, focused: bool):
    style = Style.GUTTER_ACTIVE if focused else Style.GUTTER_INACTIVE
    for number, row in enumerate(rows, top + 1):
        label = f" {number:>{width - 2}} " if number <= count else ""
        gutter = fit_row((Span(label, style),), width, fill=style)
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
    column=0, margin=0, active_styles=None,
):
    focus = router.active_control(group, row.controls) if router.focus == group else None
    focused = False
    if group in MENU_GROUPS:
        style = Style.MENU_ACTIVE if router.focus in MENU_GROUPS else Style.MENU_INACTIVE
        disabled = Style.MENU_INACTIVE
    else:
        focused = router.focus in PANE_GROUPS[group]
        style = Style.HEADER_ACTIVE if focused else Style.HEADER_INACTIVE
        disabled = Style.HEADER_DISABLED_ACTIVE if focused else Style.HEADER_INACTIVE
    styles = active_styles if focused and active_styles else None
    spans, controls = render_controls(row, width - margin, focus, style, disabled, styles)
    hits.extend(
        HitRegion(Rect(index, column + margin + control.start, control.stop - control.start, 1), group, control.action)
        for control in controls
    )
    return (Span(" " * margin, style), *spans) if margin else spans
def resize_notice(height: int, width: int) -> Screen:
    notice = f"Resize terminal to at least {MIN_TERMINAL_WIDTH} x {MIN_TERMINAL_HEIGHT}  (F10 quits)"
    rows = (fit_row((Span(notice),), width),)
    frame = TerminalFrame(height, width, rows[:height] + (fit_row((), width),) * max(0, height - 1))
    return Screen(frame, None)
