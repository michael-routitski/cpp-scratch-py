"""Filter the header catalog and track its scroll position and keyboard selection."""

from application.control_rows import ControlRow
from application.viewport import fade_overflow
from code_editor.includes import inspect_includes
from config.settings import INCLUDE_CATEGORIES, get_include_references
from terminal_kernel.text import fit_row
from terminal_kernel.types import Control, Row, Span, Style


class IncludesView:
    def __init__(self):
        self.references = get_include_references()
        self.category = None
        self.entries = ()
        self.name_width = 0
        self.selected = self.top = 0
        self._revision = None

    def filters(self) -> ControlRow:
        controls = tuple(
            Control(f"category:{category}", f"[{category}{'*' if category == self.category else ''}]")
            for category in INCLUDE_CATEGORIES
        )
        return ControlRow("", controls)

    def change_category(self, category: str) -> None:
        if category in INCLUDE_CATEGORIES:
            self.category = None if category == self.category else category
            self.selected = self.top = 0
            self._revision = None

    def refresh(self, editor) -> None:
        if self._revision == editor.revision:
            return
        previous = self.selected_name()
        present = inspect_includes(editor.buffer.text).headers
        self.entries = tuple(sorted(
            (entry for entry in self.references
             if entry.name not in present and (self.category is None or entry.category == self.category)),
            key=lambda entry: entry.name,
        ))
        self.name_width = max((len(entry.name) for entry in self.entries), default=0)
        if self._revision is not None:
            self.select_name(previous)
        self._revision = editor.revision

    def selected_name(self) -> str | None:
        return self.entries[self.selected].name if self.selected < len(self.entries) else None

    def select_name(self, name: str | None) -> None:
        for index, entry in enumerate(self.entries):
            if entry.name == name:
                self.selected = index
                return

    def clamp(self, height: int) -> None:
        last = len(self.entries) - 1
        self.top = min(max(0, self.top), max(0, last + 1 - height))
        self.selected = max(self.top, min(self.selected, self.top + height - 1, last))

    def scroll_lines(self, lines: int, height: int) -> None:
        self.top += lines
        self.clamp(height)

    def move(self, key: str, height: int) -> None:
        steps = {"up": -1, "down": 1, "page_up": -height, "page_down": height}
        if key == "home":
            self.selected = 0
        elif key == "end":
            self.selected = max(0, len(self.entries) - 1)
        else:
            self.selected = max(0, min(self.selected + steps.get(key, 0), len(self.entries) - 1))
        self.top = max(0, min(self.top, self.selected), self.selected - height + 1)
        self.clamp(height)

    def rows(self, width: int, height: int, focused: bool):
        self.clamp(height)
        if not self.entries:
            return (fit_row((Span("  No remaining headers", Style.CONTENT),), width),) + (fit_row((), width),) * (height - 1)
        rows = tuple(
            fit_row(self.entry_spans(index, focused), width)
            for index in range(self.top, self.top + height)
        )
        return fade_overflow(rows, self.top, len(self.entries))

    def entry_spans(self, index: int, focused: bool) -> Row:
        if index >= len(self.entries):
            return ()
        entry = self.entries[index]
        marker = ">" if focused and index == self.selected else " "
        name = f"<{entry.name}>"
        padding = " " * (self.name_width - len(entry.name))
        return (
            Span(f"{marker} ", Style.CONTENT), Span(name, Style.DIRECTIVE), Span(padding, Style.CONTENT),
            Span(f"  {entry.description}", Style.CONTENT),
        )

    def visible_names(self, height: int):
        return (entry.name for entry in self.entries[self.top:self.top + height])
