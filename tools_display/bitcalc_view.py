"""Render calculator memory and expression as platform-neutral rows and hits."""

from dataclasses import dataclass

from application.viewport import fade_overflow
from code_editor.highlight import find_matching_bracket
from code_editor.view import EditorView
from config.settings import BITCALC_REGISTERS, BITCALC_WIDTH
from terminal_kernel.text import cell_width, fit_row
from terminal_kernel.types import Cursor, Row, Span, Style
from tools_display.bitcalc import BitCalcResult, BitCalcState, register_value

EXPRESSION_START = len(BITCALC_REGISTERS) + 1
REGISTER_CONTROLS = (
    ("clear", "[X]"), ("left", "[<<]"), ("right", "[>>]"),
    ("left8", "[<<8]"), ("right8", "[>>8]"), ("or7f", "[|0x7F]"),
)
REGISTER_CONTROLS_WIDTH = sum(len(label) + 1 for _, label in REGISTER_CONTROLS)


@dataclass(frozen=True)
class BodyHit:
    row: int
    column: int
    width: int
    height: int
    group: str
    action: str | None = None


def register_row(
    index: int, bits: list[bool], editable: bool, decimal_edit=None,
) -> tuple[Row, tuple[tuple[int, int, str], ...]]:
    """Generate identical bit formatting for every register and editable hit ranges."""
    spans = [Span(f"{BITCALC_REGISTERS[index]}: ", Style.CONTENT)]
    hits = []
    column = 3
    for bit_index, bit in enumerate(bits):
        if bit_index and bit_index % 8 == 0:
            spans.append(Span(" ", Style.CONTENT))
            column += 1
        spans.append(Span("1" if bit else "0", Style.BIT_ONE if bit else Style.BIT_ZERO))
        if editable:
            hits.append((column, 1, f"bitcalc_reg:{index}:bit:{bit_index}"))
        column += 1
    if index < len(BITCALC_REGISTERS) - 1:
        for operation, label in REGISTER_CONTROLS:
            spans.append(Span(" ", Style.CONTENT))
            column += 1
            spans.append(Span(label, Style.MENU_INACTIVE))
            if editable:
                hits.append((column, len(label), f"bitcalc_reg:{index}:{operation}"))
            column += len(label)
    else:
        spans.append(Span(" " * REGISTER_CONTROLS_WIDTH, Style.CONTENT))
        column += REGISTER_CONTROLS_WIDTH
    decimal_column = column
    spans.append(Span(" dec:", Style.MENU_INACTIVE))
    column += len(" dec:")
    decimal_text = decimal_edit.editor.buffer.text if decimal_edit is not None else str(register_value(bits))
    has_value = register_value(bits) != 0
    decimal_style = Style.ERROR if decimal_edit is not None and decimal_edit.invalid else (
        Style.BIT_ONE if has_value else Style.BIT_ZERO
    )
    if decimal_edit is not None and decimal_edit.editor.has_selection and not decimal_edit.invalid:
        decimal_style = Style.BIT_ONE_SELECTED if has_value else Style.BIT_ZERO_SELECTED
    spans.append(Span(decimal_text, decimal_style))
    if editable:
        hits.append((decimal_column, len(" dec:") + max(1, len(decimal_text)), f"bitcalc_decimal:{index}"))
    return tuple(spans), tuple(hits)


class BitCalcView:
    def __init__(self):
        self.state = BitCalcState()
        self.editor_view = EditorView()
        self.top = self.left = 0
        self.follow_caret = True
        self.was_expression_focused = False
        self.was_decimal_focused = False
        self.last_height = 1

    @property
    def line_count(self) -> int:
        return EXPRESSION_START + len(self.state.expression.buffer.lines) + len(self.state.diagnostics)

    @property
    def code_start(self) -> int:
        return EXPRESSION_START

    def clamp(self, width: int, height: int) -> None:
        longest = max(
            3 + BITCALC_WIDTH + 7 + REGISTER_CONTROLS_WIDTH +
            max(
                len(" dec:") + len(
                    self.state.decimal_edit.editor.buffer.text
                    if self.state.decimal_edit is not None and self.state.decimal_edit.register_index == index
                    else str(register_value(register))
                )
                for index, register in enumerate(self.state.registers)
            ),
            *(cell_width(line) + 1 for line in self.state.expression.buffer.lines),
            *(cell_width(line) for line in self.state.diagnostics),
        )
        self.top = max(0, min(self.top, self.line_count - height))
        self.left = max(0, min(self.left, longest - width))

    def scroll(self, key: str, width: int, height: int) -> None:
        self.follow_caret = False
        self.top += {"up": -1, "down": 1, "page_up": -height, "page_down": height,
                     "home": -self.line_count, "end": self.line_count}.get(key, 0)
        self.left += {"left": -1, "right": 1}.get(key, 0)
        self.clamp(width, height)

    def scroll_lines(self, lines: int, width: int, height: int) -> None:
        self.follow_caret = False
        self.top += lines
        self.clamp(width, height)

    def expression_key(self, key, height: int) -> None:
        if self.state.running:
            return
        editor = self.state.expression
        editor.key(key, max(1, height))
        self.follow_caret = True

    def place_caret(self, row: int, column: int) -> None:
        if self.state.running:
            return
        self.editor_view.top = max(0, self.top - EXPRESSION_START)
        self.editor_view.left = self.left
        self.editor_view.place_caret(self.state.expression, row, column)
        self.follow_caret = True

    def publish(self, result: BitCalcResult, height: int) -> None:
        self.state.publish(result)
        self.follow_caret = False
        if result.registers is None:
            self.top = max(0, EXPRESSION_START + len(self.state.expression.buffer.lines) - max(0, height - 1))
        else:
            self.top = 0
        self.left = 0

    def caret_position(self, width: int, height: int, expression_focused: bool) -> Cursor | None:
        decimal_edit = self.state.decimal_edit
        decimal_focused = self.was_decimal_focused
        editor = self.state.expression
        caret = editor.buffer.caret
        row = EXPRESSION_START + caret.row
        column = cell_width(editor.buffer.lines[caret.row][:caret.column])
        if decimal_focused and decimal_edit is not None:
            row = decimal_edit.register_index
            column = (
                3 + BITCALC_WIDTH + 7 + REGISTER_CONTROLS_WIDTH + len(" dec:")
                + decimal_edit.editor.buffer.caret.column
            )
            if self.follow_caret:
                self.top = max(0, min(self.top, row), row - height + 1)
                self.left = max(0, min(self.left, column), column - width + 1)
            self.clamp(width, height)
            row, column = row - self.top, column - self.left
            return Cursor(row, column) if 0 <= row < height and 0 <= column < width else None
        self.was_decimal_focused = False
        if expression_focused and not self.was_expression_focused:
            self.follow_caret = True
        self.was_expression_focused = expression_focused
        if expression_focused and self.follow_caret and not self.state.running:
            self.top = max(0, min(self.top, row), row - height + 1)
            self.left = max(0, min(self.left, column), column - width + 1)
        self.clamp(width, height)
        row, column = row - self.top, column - self.left
        if expression_focused and not self.state.running and 0 <= row < height and 0 <= column < width:
            return Cursor(row, column)
        return None

    def row_at(
        self, index: int, matching, header_style=Style.HEADER_ACTIVE,
        button_style=Style.HEADER_DISABLED_ACTIVE,
    ) -> tuple[Row, tuple[tuple[int, int, str], ...]]:
        if index < len(BITCALC_REGISTERS):
            editable = index < len(BITCALC_REGISTERS) - 1 and not self.state.running
            edit = self.state.decimal_edit
            decimal_edit = edit if edit is not None and edit.register_index == index else None
            return register_row(index, self.state.registers[index], editable, decimal_edit)
        if index == EXPRESSION_START - 1:
            return (
                (Span("Code:    ", header_style), Span("[Copy]", button_style),
                 Span(" ", header_style), Span("[Copy All]", button_style)),
                ((9, 6, "bitcalc_copy_expression"), (16, 10, "bitcalc_copy_all"))
                if not self.state.running else (),
            )
        editor = self.state.expression
        line = index - EXPRESSION_START
        if line < len(editor.buffer.lines):
            return self.editor_view.render_line(editor.buffer.lines, line, None, editor.selection_range, matching), ()
        diagnostic = line - len(editor.buffer.lines)
        if diagnostic < len(self.state.diagnostics):
            return (Span(self.state.diagnostics[diagnostic], Style.ERROR),), ()
        return (), ()

    def render(
        self, width: int, height: int, expression_focused: bool,
        decimal_focused: bool = False, header_style=Style.HEADER_ACTIVE,
        button_style=Style.HEADER_DISABLED_ACTIVE,
    ):
        self.last_height = height
        if decimal_focused and not self.was_decimal_focused:
            self.follow_caret = True
        self.was_decimal_focused = decimal_focused
        cursor = self.caret_position(width, height, expression_focused)
        editor = self.state.expression
        matching = find_matching_bracket(editor.buffer.lines, editor.buffer.caret)
        rows, hits = [], []
        for row in range(height):
            index = self.top + row
            spans, controls = self.row_at(index, matching, header_style, button_style)
            fill = header_style if index == EXPRESSION_START - 1 else Style.NORMAL
            rows.append(fit_row(spans, width, self.left, fill=fill))
            for column, length, action in controls:
                start, end = max(0, column - self.left), min(width, column + length - self.left)
                if start < end:
                    group = "bitcalc_decimal" if action.startswith("bitcalc_decimal:") else "tools"
                    hits.append(BodyHit(row, start, end - start, 1, group, action))
        first = max(0, EXPRESSION_START - self.top)
        last = min(height, EXPRESSION_START + len(editor.buffer.lines) - self.top)
        if first < last and not self.state.running:
            hits.append(BodyHit(first, 0, width, last - first, "bitcalc_expression"))
        return fade_overflow(tuple(rows), self.top, self.line_count), tuple(hits), cursor
