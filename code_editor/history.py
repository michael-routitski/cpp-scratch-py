"""Store reversible edits and restore the caret with each undo or redo."""

from dataclasses import dataclass, field

from code_editor.buffer import Position, SourceBuffer


@dataclass(frozen=True)
class Edit:
    start: Position
    removed: str
    inserted: str
    before: Position
    after: Position

    def revert(self, buffer: SourceBuffer) -> None:
        buffer.replace(self.start, self.start.after(self.inserted), self.removed)
        buffer.caret = self.before

    def apply(self, buffer: SourceBuffer) -> None:
        buffer.replace(self.start, self.start.after(self.removed), self.inserted)
        buffer.caret = self.after


@dataclass
class EditHistory:
    undo_stack: list[Edit] = field(default_factory=list)
    redo_stack: list[Edit] = field(default_factory=list)

    def record(self, edit: Edit) -> None:
        self.undo_stack.append(edit)
        self.redo_stack.clear()

    def undo(self, buffer: SourceBuffer) -> None:
        if self.undo_stack:
            edit = self.undo_stack.pop()
            edit.revert(buffer)
            self.redo_stack.append(edit)

    def redo(self, buffer: SourceBuffer) -> None:
        if self.redo_stack:
            edit = self.redo_stack.pop()
            edit.apply(buffer)
            self.undo_stack.append(edit)
