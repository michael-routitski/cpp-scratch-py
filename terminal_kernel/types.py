"""Define platform-neutral terminal events, controls, styles, and frames."""

from dataclasses import dataclass
from enum import Enum, auto


class Style(Enum):
    NORMAL = auto()
    HEADER_INACTIVE = auto()
    HEADER_ACTIVE = auto()
    HEADER_DISABLED_ACTIVE = auto()
    HEADER_DISABLED_INACTIVE = auto()
    GUTTER_ACTIVE = auto()
    GUTTER_INACTIVE = auto()
    STATUS_BAR = auto()
    MENU_INACTIVE = auto()
    MENU_ACTIVE = auto()
    MENU_DISABLED = auto()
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
class Wheel:
    row: int
    column: int
    steps: int


@dataclass(frozen=True)
class Control:
    action: str
    label: str
    enabled: bool = True
