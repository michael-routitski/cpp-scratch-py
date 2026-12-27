"""Define platform-neutral terminal events, controls, styles, and frames."""

from dataclasses import dataclass
from enum import Enum, auto


class Style(Enum):
    NORMAL = auto()
    FOCUS = auto()
    DISABLED = auto()
    LABEL = auto()
    HEADER = auto()
    HEADER_TITLE = auto()
    HEADER_TITLE_FOCUS = auto()
    HEADER_FOCUS = auto()
    HEADER_DISABLED = auto()
    SUCCESS = auto()
    ERROR = auto()
    DIRECTIVE = auto()
    PARENTHESIS = auto()
    BRACE = auto()


@dataclass(frozen=True)
class Span:
    text: str
    style: Style = Style.NORMAL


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


@dataclass(frozen=True)
class Control:
    action: str
    label: str
    enabled: bool = True
