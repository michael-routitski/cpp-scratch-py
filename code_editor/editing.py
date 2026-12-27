"""Apply source editing, indentation, caret movement, and history actions."""

from dataclasses import dataclass, field

from code_editor.buffer import SOURCE_TEMPLATE, Position, SourceBuffer
from code_editor.history import Edit, EditHistory
from terminal_kernel.types import Key


@dataclass
class Editor:
    buffer: SourceBuffer = field(default_factory=SourceBuffer)
    history: EditHistory = field(default_factory=EditHistory)
    revision: int = 0

    @classmethod
    def new_scratchpad(cls) -> "Editor":
        return cls(SourceBuffer(lines=SOURCE_TEMPLATE.split("\n")))

    def reset(self) -> None:
        self.replace_source(SOURCE_TEMPLATE)

    def clear(self) -> None:
        self.replace_source("")

    def replace_source(self, text: str) -> None:
        end = Position(len(self.buffer.lines) - 1, len(self.buffer.lines[-1]))
        self.replace(Position(), end, text, caret=Position())

    def replace(
        self, start: Position, end: Position, text: str, caret: Position | None = None,
    ) -> None:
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

    def key(self, key: Key, page_height: int) -> None:
        caret = self.buffer.caret
        if key.name == "backspace":
            self.replace(self.buffer.previous(caret), caret, "")
        elif key.name == "delete":
            self.replace(caret, self.buffer.following(caret), "")
        elif key.name in ("text", "enter", "indent"):
            text = {"enter": "\n", "indent": "    "}.get(key.name, key.text)
            self.replace(caret, caret, text)
        elif key.name in ("undo", "redo"):
            self.apply_history(key.name)
        else:
            self.move(key.name, page_height)

    def apply_history(self, action: str) -> None:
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
