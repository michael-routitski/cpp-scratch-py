"""Store source lines and a caret, and replace arbitrary source ranges."""

from dataclasses import dataclass, field

SOURCE_TEMPLATE = (
    '#include <cstdint>\n'
    '#include <iostream>\n'
    '\n'
    'int main() {\n'
    '    std::cout << "starting execution..." << \'\\n\';\n'
    '\n'
    '\tstd::cout << \'\\n\' << "execution complated" << \'\\n\';\n'
    '}\n'
)


@dataclass(frozen=True, order=True)
class Position:
    row: int = 0
    column: int = 0

    def after(self, text: str) -> "Position":
        parts = text.split("\n")
        if len(parts) == 1:
            return Position(self.row, self.column + len(text))
        return Position(self.row + len(parts) - 1, len(parts[-1]))


@dataclass
class SourceBuffer:
    lines: list[str] = field(default_factory=lambda: [""])
    caret: Position = Position()

    @property
    def text(self) -> str:
        return "\n".join(self.lines)

    def text_between(self, start: Position, stop: Position) -> str:
        if start.row == stop.row:
            return self.lines[start.row][start.column:stop.column]
        return "\n".join((
            self.lines[start.row][start.column:],
            *self.lines[start.row + 1:stop.row],
            self.lines[stop.row][:stop.column],
        ))

    def replace(self, start: Position, stop: Position, text: str) -> Position:
        prefix = self.lines[start.row][:start.column]
        suffix = self.lines[stop.row][stop.column:]
        self.lines[start.row:stop.row + 1] = (prefix + text + suffix).split("\n")
        return start.after(text)

    def whole_line_range(self, row: int) -> tuple[Position, Position, Position]:
        """Return the edit bounds and resulting caret for deleting a logical line."""
        if row + 1 < len(self.lines):
            return Position(row), Position(row + 1), Position(row)
        end = Position(row, len(self.lines[row]))
        if row > 0:
            return Position(row - 1, len(self.lines[row - 1])), end, Position(row - 1)
        return Position(), end, Position()

    def previous(self, position: Position) -> Position:
        if position.column:
            return Position(position.row, position.column - 1)
        if position.row:
            return Position(position.row - 1, len(self.lines[position.row - 1]))
        return position

    def following(self, position: Position) -> Position:
        if position.column < len(self.lines[position.row]):
            return Position(position.row, position.column + 1)
        if position.row + 1 < len(self.lines):
            return Position(position.row + 1, 0)
        return position
