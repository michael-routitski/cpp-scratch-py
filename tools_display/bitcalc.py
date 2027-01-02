"""Own calculator working memory, source generation and immutable result data."""

import re
from dataclasses import dataclass

from code_editor.buffer import Position
from code_editor.editing import Editor
from config.settings import BITCALC_REGISTERS, BITCALC_WIDTH, get_bitcalc_template

Register = tuple[bool, ...]
Registers = tuple[Register, ...]


@dataclass(frozen=True)
class BitCalcResult:
    registers: Registers | None = None
    diagnostics: tuple[str, ...] = ()


@dataclass
class DecimalRegisterEdit:
    register_index: int
    original: Register
    editor: Editor
    invalid: bool = False


def parse_registers(output: bytes) -> Registers:
    """Require a complete, ordered binary line for every register."""
    lines = output.splitlines()
    if len(lines) != len(BITCALC_REGISTERS):
        raise ValueError(f"Expected {len(BITCALC_REGISTERS)} binary register lines")
    result = []
    for name, line in zip(BITCALC_REGISTERS, lines):
        prefix = name.encode() + b":"
        digits = line[len(prefix):]
        if not line.startswith(prefix) or len(digits) != BITCALC_WIDTH or any(bit not in b"01" for bit in digits):
            raise ValueError(f"Invalid binary register {name}")
        result.append(tuple(bit == ord("1") for bit in digits))
    return tuple(result)


def zero_registers() -> list[list[bool]]:
    return [[False] * BITCALC_WIDTH for _ in BITCALC_REGISTERS]


def register_value(register: Register | list[bool]) -> int:
    return int("".join("1" if bit else "0" for bit in register), 2)


def format_register_line(name: str, register: Register | list[bool]) -> str:
    bits = "".join("1" if bit else "0" for bit in register)
    grouped = "'".join(bits[start:start + 8] for start in range(0, BITCALC_WIDTH, 8))
    return f"{name}: 0b{grouped} (={register_value(register)})"


class BitCalcState:
    HISTORY_LIMIT = 8

    def __init__(self):
        self.registers = zero_registers()
        self.history = [self.snapshot()]
        self.history_index = 0
        self.expression = Editor()
        self.running = False
        self.diagnostics: tuple[str, ...] = ()
        self.decimal_edit: DecimalRegisterEdit | None = None

    def snapshot(self) -> Registers:
        return tuple(tuple(register) for register in self.registers)

    def copy_all_text(self) -> str:
        variables = (
            format_register_line(name, register)
            for name, register in zip(BITCALC_REGISTERS, self.registers)
        )
        return "\n".join(variables) + "\n\n" + self.expression.buffer.text

    def begin_decimal_edit(self, index: int) -> bool:
        if self.running or not 0 <= index < len(BITCALC_REGISTERS) - 1:
            return False
        self.cancel_decimal_edit()
        text = str(register_value(self.registers[index]))
        editor = Editor()
        editor.replace_source(text)
        editor.selection_anchor = Position()
        editor.buffer.caret = Position(0, len(text))
        self.decimal_edit = DecimalRegisterEdit(index, tuple(self.registers[index]), editor)
        return True

    def decimal_key(self, key) -> None:
        edit = self.decimal_edit
        if edit is None or self.running:
            return
        if key.name == "escape":
            self.cancel_decimal_edit()
            return
        if key.name == "enter":
            self.finish_decimal_edit()
            return
        if key.name == "text":
            if not key.text or any(character < "0" or character > "9" for character in key.text):
                return
        elif key.name not in (
            "backspace", "delete", "left", "right", "home", "end", "shift_left", "shift_right",
        ):
            return
        edit.editor.key(key, 1)
        text = edit.editor.buffer.text
        value = int(text) if text else 0
        maximum = (1 << BITCALC_WIDTH) - 1
        edit.invalid = value > maximum
        if not edit.invalid:
            self.registers[edit.register_index] = [
                bool(value & (1 << bit)) for bit in range(BITCALC_WIDTH - 1, -1, -1)
            ]

    def finish_decimal_edit(self) -> bool:
        if self.decimal_edit is None:
            return True
        if self.decimal_edit.invalid:
            return False
        self.decimal_edit = None
        return True

    def cancel_decimal_edit(self) -> None:
        if self.decimal_edit is None:
            return
        index = self.decimal_edit.register_index
        self.registers[index] = list(self.decimal_edit.original)
        self.decimal_edit = None

    @property
    def can_history_back(self) -> bool:
        return self.history_index > 0 and not self.running

    @property
    def can_history_forward(self) -> bool:
        return self.history_index + 1 < len(self.history) and not self.running

    def history_back(self) -> None:
        if self.can_history_back:
            self.history_index -= 1
            self.registers = [list(register) for register in self.history[self.history_index]]

    def history_forward(self) -> None:
        if self.can_history_forward:
            self.history_index += 1
            self.registers = [list(register) for register in self.history[self.history_index]]

    def reset(self) -> None:
        if not self.running:
            self.registers = zero_registers()
            self.diagnostics = ()

    def edit_register(self, index: int, operation: str) -> None:
        if self.running or not 0 <= index < len(BITCALC_REGISTERS) - 1:
            return
        register = self.registers[index]
        if operation == "clear":
            self.registers[index] = [False] * BITCALC_WIDTH
        elif operation == "left":
            self.registers[index] = register[1:] + [False]
        elif operation == "right":
            self.registers[index] = [False] + register[:-1]
        elif operation == "left8":
            self.registers[index] = register[8:] + [False] * 8
        elif operation == "right8":
            self.registers[index] = [False] * 8 + register[:-8]
        elif operation == "or7f":
            register[-8:] = [True] * 8
        elif operation.startswith("bit:"):
            bit = int(operation.removeprefix("bit:"))
            if 0 <= bit < BITCALC_WIDTH:
                register[bit] = not register[bit]

    def source(self) -> str:
        expression = terminated_expression(self.expression.buffer.text)
        referenced = referenced_registers(expression)
        replacements = {
            name: "".join("1" if bit else "0" for bit in register)
            if name in referenced else "0" * BITCALC_WIDTH
            for name, register in zip(BITCALC_REGISTERS, self.registers)
        }
        replacements["EXPRESSION"] = expression
        names = "|".join((*BITCALC_REGISTERS, "EXPRESSION"))
        return re.sub(r"@(" + names + r")@", lambda m: replacements[m[1]], get_bitcalc_template())

    def publish(self, result: BitCalcResult) -> None:
        if result.registers is not None:
            self.registers = [list(register) for register in result.registers]
            current = tuple(tuple(register) for register in self.registers)
            latest = self.history[-1]
            if current != latest:
                del self.history[self.history_index + 1:]
                self.history.append(current)
                if len(self.history) > self.HISTORY_LIMIT:
                    self.history.pop(0)
                self.history_index = len(self.history) - 1
            else:
                self.history_index = len(self.history) - 1
        self.diagnostics = result.diagnostics
        self.running = False


def terminated_expression(expression: str) -> str:
    """Trim surrounding whitespace and ensure nonempty code ends in a semicolon."""
    trimmed = expression.strip()
    if trimmed and not trimmed.endswith(";"):
        return trimmed + ";"
    return trimmed


def referenced_registers(expression: str) -> set[str]:
    """Find register tokens in executable code, ignoring comments and literals."""
    code = re.sub(
        r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|'
        r"'(?:\\.|[^'\\])*'",
        " ",
        expression,
    )
    names = "|".join(BITCALC_REGISTERS)
    return set(re.findall(r"\b(" + names + r")\b", code))
