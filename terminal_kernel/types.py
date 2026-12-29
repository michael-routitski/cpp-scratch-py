"""Define platform-neutral terminal events, controls, styles, and frames."""

from dataclasses import dataclass

from config.settings import Style


@dataclass(frozen=True)
class Span:
    text: str
    style: Style = Style.NORMAL
    # Overflow rows retain their syntax style and carry only this visual tone.
    dim: int = 0


Row = tuple[Span, ...]


@dataclass(frozen=True)
class Cursor:
    row: int
    column: int


@dataclass(frozen=True)
class TerminalFrame:
    height: int
    width: int
    rows: tuple[Row, ...]
    cursor: Cursor | None = None


@dataclass(frozen=True)
class Key:
    name: str
    text: str = ""


@dataclass(frozen=True)
class Click:
    row: int
    column: int
    double: bool = False


@dataclass(frozen=True)
class Wheel:
    row: int
    column: int
    steps: int


@dataclass(frozen=True)
class Control:
    action: str
    label: str
    enabled: bool = True
