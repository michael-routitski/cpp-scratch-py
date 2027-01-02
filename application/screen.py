"""Compose all pane rows, focus targets and the cursor into a complete frame."""
from dataclasses import dataclass
from code_editor.view import EditorView
from config.settings import MIN_TERMINAL_HEIGHT, MIN_TERMINAL_WIDTH, PATH_GUTTER
from application.layout import Layout, Rect, PaneSizing, maximized_layout, screen_layout
from terminal_kernel.text import fit_row
from terminal_kernel.types import Cursor, Span, Style, TerminalFrame
from application.screen_parts import (
    HitRegion, PANE_GROUPS, SOURCE_ACTIVE_CONTROL_STYLES, control_line, footer_mode_bar,
    maximize_header, numbered_rows, resize_header, simple_header,
)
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
        self, height, width, editor, assembly, output, tools, export, mirror,
        controls, router, running, sizing: PaneSizing | None = None,
        maximized: str | None = None, footer_mode: str = "options", application_path: str = "",
    ):
        if maximized in ("source", "assembly", "output", "tools"):
            return self.compose_maximized(
                height, width, editor, assembly, output, tools, controls, router,
                running, maximized,
            )
        layout = screen_layout(
            height, width, len(editor.buffer.lines), len(assembly.lines),
            len(output.lines), tools.line_count,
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
        tools_cursor = self.lower_panes(rows, hits, layout, output, tools, controls, router)
        if tools_cursor is not None:
            cursor = tools_cursor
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
        self, height, width, editor, assembly, output, tools, controls, router,
        running, pane,
    ):
        layout = maximized_layout(
            height, width, pane, len(editor.buffer.lines), len(assembly.lines),
            len(output.lines), tools.line_count,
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
            tool_header = control_line(
                controls["tools_controls"], "tools_controls", 0, width, router, hits,
                margin=layout.tools_gutter,
                active_styles={"bitcalc_run": Style.RUN_ACTIVE, "bitcalc_reset": Style.RESET_ACTIVE},
            )
            rows.append(maximize_header(tool_header, width, True, True))
            references, cursor = self.tools_body(layout, tools, router, hits, True)
            rows.extend(references)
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
    def lower_panes(self, rows, hits, layout, output, tools, controls, router):
        left, right = layout.output, layout.tools
        output_focused = router.focus == "output"
        tools_focused = router.focus in PANE_GROUPS["tools_controls"]
        output_title = output.header(left.width, focused=output_focused, margin=layout.output_gutter)
        tools_title = control_line(
            controls["tools_controls"], "tools_controls", right.row - 1, right.width, router, hits,
            column=right.column, margin=layout.tools_gutter,
            active_styles={"bitcalc_run": Style.RUN_ACTIVE, "bitcalc_reset": Style.RESET_ACTIVE},
            resize_buttons="^ v ",
        )
        output_title = maximize_header(output_title, left.width, output_focused, False)
        tools_title = maximize_header(tools_title, right.width, tools_focused, False)
        rows.append((*output_title, *tools_title))
        results = numbered_rows(
            output.rows(layout.output_text.width, left.height), output.top, len(output.lines),
            layout.output_gutter, output_focused,
        )
        references, cursor = self.tools_body(layout, tools, router, hits, tools_focused)
        first_tool_row, *tool_rows = references
        rows.append((*output.status(left.width, margin=layout.output_gutter, focused=output_focused), *first_tool_row))
        rows.extend((*result, *reference) for result, reference in zip(results, tool_rows))
        hits.append(HitRegion(left, "output"))
        hits.extend((
            HitRegion(Rect(right.row - 1, right.column, 1, 1), "tools", "resize_ctrl_up"),
            HitRegion(Rect(right.row - 1, right.column + 2, 1, 1), "tools", "resize_ctrl_down"),
        ))
        hits.extend((
            HitRegion(Rect(left.row - 2, left.column + left.width - 4, 3, 1), "output", "maximize_output"),
            HitRegion(Rect(right.row - 1, right.column + right.width - 4, 3, 1), "tools", "maximize_tools"),
        ))
        return cursor

    def tools_body(self, layout, tools, router, hits, focused):
        rect = layout.tools
        text = layout.tools_text
        cursor = None
        if tools.mode == "includes":
            view = tools.includes
            body = view.rows(text.width, rect.height, focused)
            top = view.top
            hits.extend(
                HitRegion(Rect(rect.row + index, rect.column, rect.width, 1), "tools", f"include:{name}")
                for index, name in enumerate(view.visible_names(rect.height))
            )
        else:
            view = tools.bitcalc
            header_style = Style.HEADER_ACTIVE if focused else Style.HEADER_INACTIVE
            button_style = Style.HEADER_DISABLED_ACTIVE if focused else Style.HEADER_INACTIVE
            body, regions, caret = view.render(
                text.width, rect.height, router.focus == "bitcalc_expression",
                router.focus == "bitcalc_decimal", header_style, button_style,
            )
            top = view.top
            hits.extend(
                HitRegion(Rect(text.row + hit.row, text.column + hit.column, hit.width, hit.height),
                          hit.group, hit.action) for hit in regions
            )
            if caret is not None:
                cursor = Cursor(text.row + caret.row, text.column + caret.column)
        hits.append(HitRegion(rect, "tools"))
        if tools.mode == "bitcalc":
            return numbered_rows(
                body, top, tools.line_count, layout.tools_gutter, focused,
                first_numbered_row=tools.bitcalc.code_start,
                number_count=len(tools.bitcalc.state.expression.buffer.lines),
                row_backgrounds={tools.bitcalc.code_start - 1: header_style},
            ), cursor
        return numbered_rows(body, top, tools.line_count, layout.tools_gutter, focused), cursor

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
def resize_notice(height: int, width: int) -> Screen:
    notice = f"Resize terminal to at least {MIN_TERMINAL_WIDTH} x {MIN_TERMINAL_HEIGHT}  (F10 quits)"
    rows = (fit_row((Span(notice),), width),)
    frame = TerminalFrame(height, width, rows[:height] + (fit_row((), width),) * max(0, height - 1))
    return Screen(frame, None)
