"""Apply source editing, indentation, caret movement, and history actions."""

from dataclasses import dataclass, field

from code_editor.buffer import Position, SourceBuffer
from code_editor.formatter import format_source
from code_editor.history import Edit, EditHistory
from code_editor.includes import inspect_includes
from config.settings import TAB_WIDTH, get_source_template
from terminal_kernel.types import Key


@dataclass
class Editor:
    buffer: SourceBuffer = field(default_factory=SourceBuffer)
    history: EditHistory = field(default_factory=EditHistory)
    revision: int = 0
    copied_text: str | None = None
    selection_anchor: Position | None = None

    @property
    def copied_line(self) -> str | None:
        """Compatibility view for callers that previously inspected the line clipboard."""
        return self.copied_text

    @property
    def selection_range(self) -> tuple[Position, Position] | None:
        if self.selection_anchor is None or self.selection_anchor == self.buffer.caret:
            return None
        return tuple(sorted((self.selection_anchor, self.buffer.caret)))

    @property
    def has_selection(self) -> bool:
        return self.selection_range is not None

    def clear_selection(self) -> None:
        self.selection_anchor = None

    @classmethod
    def new_scratchpad(cls) -> "Editor":
        return cls(SourceBuffer(lines=get_source_template().split("\n")))

    def reset(self) -> None:
        self.replace_source(get_source_template())

    def clear(self) -> None:
        self.replace_source("")

    def format_source(self) -> bool:
        """Format the complete buffer as one undoable source edit."""
        formatted = format_source(self.buffer.text)
        if formatted == self.buffer.text:
            return False
        caret = self.buffer.caret
        new_lines = formatted.split("\n")
        after = Position(min(caret.row, len(new_lines) - 1), min(caret.column, len(new_lines[min(caret.row, len(new_lines) - 1)])))
        end = Position(len(self.buffer.lines) - 1, len(self.buffer.lines[-1]))
        self.replace(Position(), end, formatted, caret=after)
        return True

    def insert_include(self, name: str) -> None:
        includes = inspect_includes(self.buffer.text)
        if name in includes.headers:
            return
        row = includes.insertion_row
        directive = f"#include <{name}>"
        lines, caret = self.buffer.lines, self.buffer.caret
        if row < len(lines):
            position = Position(row)
            if caret.row >= row:
                caret = Position(caret.row + 1, caret.column)
            self.replace(position, position, directive + "\n", caret=caret)
        else:
            position = Position(len(lines) - 1, len(lines[-1]))
            self.replace(position, position, "\n" + directive, caret=caret)

    def copy_line(self) -> None:
        self.copied_text = self.buffer.lines[self.buffer.caret.row]

    def cut_line(self) -> None:
        self.copy_line()
        row = self.buffer.caret.row
        start, end, caret = self.buffer.whole_line_range(row)
        self.replace(start, end, "", caret=caret)

    def paste_line(self) -> None:
        if self.copied_text is None:
            return
        row = self.buffer.caret.row
        current = self.buffer.lines[row]
        end = Position(row, len(current))
        if current.strip():
            self.replace(end, end, "\n" + self.copied_text, caret=Position(row + 1))
        else:
            self.replace(Position(row), end, self.copied_text, caret=Position(row))

    def copy_selection(self) -> bool:
        selected = self.selection_range
        if selected is None:
            return False
        self.copied_text = self.buffer.text_between(*selected)
        return True

    def cut_selection(self) -> bool:
        selected = self.selection_range
        if selected is None:
            return False
        self.copied_text = self.buffer.text_between(*selected)
        self.replace(*selected, "", caret=selected[0])
        return True

    def paste_selection(self) -> bool:
        if self.copied_text is None:
            return False
        selected = self.selection_range
        start, end = selected if selected is not None else (self.buffer.caret, self.buffer.caret)
        self.replace(start, end, self.copied_text, caret=start.after(self.copied_text))
        return True

    def replace_source(self, text: str) -> None:
        end = Position(len(self.buffer.lines) - 1, len(self.buffer.lines[-1]))
        self.replace(Position(), end, text, caret=Position())

    def replace_external(self, text: str) -> bool:
        """Replace the buffer from an external file without creating undo history."""
        if self.buffer.text == text:
            return False
        self.buffer = SourceBuffer(lines=text.split("\n"), caret=Position())
        self.history = EditHistory()
        self.clear_selection()
        self.revision += 1
        return True

    def replace(
        self, start: Position, end: Position, text: str, caret: Position | None = None,
    ) -> None:
        self.clear_selection()
        removed = self.buffer.text_between(start, end)
        if removed == text:
            if caret is not None:
                self.buffer.caret = caret
            return
        before = self.buffer.caret
        inserted_end = self.buffer.replace(start, end, text)
        after = inserted_end if caret is None else caret
        self.buffer.caret = after
        self.history.record(Edit(start, removed, text, before, after))
        self.revision += 1

    def key(self, key: Key, page_height: int, editable: bool = True) -> None:
        if not editable and key.name not in (
            "left", "right", "home", "end", "up", "down", "page_up", "page_down",
        ):
            return
        movement = key.name.removeprefix("shift_")
        navigation = ("left", "right", "home", "end", "up", "down", "page_up", "page_down")
        if movement in navigation:
            if key.name.startswith("shift_"):
                if self.selection_anchor is None:
                    self.selection_anchor = self.buffer.caret
                self.move(movement, page_height)
            elif self.selection_range is not None:
                self.collapse_selection(movement)
            else:
                self.move(movement, page_height)
            return

        caret = self.buffer.caret
        selected = self.selection_range
        if key.name == "backspace":
            start, end = selected if selected is not None else (self.buffer.previous(caret), caret)
            self.replace(start, end, "")
        elif key.name == "delete":
            start, end = selected if selected is not None else (caret, self.buffer.following(caret))
            self.replace(start, end, "")
        elif key.name in ("text", "enter", "indent", "tab"):
            text = {"enter": "\n", "indent": " " * TAB_WIDTH, "tab": "\t"}.get(key.name, key.text)
            start, end = selected if selected is not None else (caret, caret)
            self.replace(start, end, text)
        elif key.name in ("undo", "redo"):
            self.apply_history(key.name)

    def collapse_selection(self, movement: str) -> None:
        start, end = self.selection_range
        self.buffer.caret = start if movement in ("left", "up", "home", "page_up") else end
        self.clear_selection()

    def apply_history(self, action: str) -> None:
        self.clear_selection()
        history = self.history
        if action == "undo" and history.undo_stack:
            history.undo(self.buffer)
            self.revision += 1
        elif action == "redo" and history.redo_stack:
            history.redo(self.buffer)
            self.revision += 1

    def move(self, key: str, page_height: int) -> None:
        caret = self.buffer.caret
        lines = self.buffer.lines
        if key == "left":
            self.buffer.caret = self.buffer.previous(caret)
        elif key == "right":
            self.buffer.caret = self.buffer.following(caret)
        elif key in ("home", "end"):
            self.buffer.caret = Position(caret.row, 0 if key == "home" else len(lines[caret.row]))
        elif key in ("up", "down", "page_up", "page_down"):
            change = {"up": -1, "down": 1, "page_up": -page_height, "page_down": page_height}[key]
            row = min(max(0, caret.row + change), len(lines) - 1)
            self.buffer.caret = Position(row, min(caret.column, len(lines[row])))
