"""Define the scratchpad's shared settings, display roles, and terminal palette."""

import csv
import re
from dataclasses import dataclass
from enum import Enum, auto
from functools import lru_cache
from pathlib import Path

MIN_TERMINAL_WIDTH = 40
MIN_TERMINAL_HEIGHT = 12
SOURCE_WIDTH_PERCENT = 50
MIN_OUTPUT_HEIGHT = 3
MIN_LINE_NUMBER_DIGITS = 2
MIN_PANE_CONTENT_LINES = 1
MIN_PANE_CONTENT_COLUMNS = 8
TAB_WIDTH = 4
WHEEL_LINES = 3
OVERFLOW_DIM_SOFT = 1
OVERFLOW_DIM_STRONG = 2
INPUT_POLL_MS = 35
ESCAPE_DELAY_MS = 25
PATH_GUTTER = " > "
TEMPLATE_SOURCE_PATH = Path(__file__).with_name("template.cpp")
BITCALC_TEMPLATE_PATH = Path(__file__).with_name("bitcalc_template.cpp")
BITCALC_REGISTERS = ("a", "b", "c", "d", "e", "f", "g", "h", "r")
BITCALC_WIDTH = 64
INCLUDES_CSV_PATH = Path(__file__).with_name("includes.csv")
ASM_COMMENTS_PATH = Path(__file__).with_name("assembly_comments.csv")
ASM_COMMENT_COLUMN = 40
ASM_COMMENT_MIN_LENGTH = 32
ASM_COMMENT_MAX_LENGTH = 64
INCLUDE_CATEGORIES = ("numerics", "strings", "STL", "IO")
MAX_INCLUDE_DESCRIPTION = 32

SHORTCUTS = (
    "F1 Help | F2 Compiler options | F3 Application path | F5 Run | Alt+Arrows Focus | F10/Ctrl+C Quit | "
    "Ctrl+Alt+X/C/V Cut/Copy/Paste | Shift+Arrows Select | "
    "Shift+Alt/Ctrl+Arrows Resize | "
    "Ctrl+Z Undo | Ctrl+Y Redo | Tab in Tools: sections | Enter/Space Select | Enter Export/Save path | "
    "Arrows/Home/End/PgUp/PgDn Navigate | Backspace/Del Delete text"
)
COMPILER_FAMILIES = ("gcc", "clang")
PREFERRED_COMPILER_FAMILY = "clang"
OPTIMIZATIONS = ("-O0", "-O1", "-O2", "-O3", "-Os")
DEFAULT_OPTIMIZATION = "-O0"
DEFAULT_DEBUG = True
CPP_STANDARD = "c++17"
PROBE_TIMEOUT = 2
PROBE_OUTPUT_LIMIT = 16 * 1024
COMPILE_TIMEOUT = 15
PROGRAM_TIMEOUT = 5
OUTPUT_LIMIT_MIB = 1
ASSEMBLY_LIMIT_MIB = 4
MEBIBYTE = 1024 * 1024
OUTPUT_LIMIT = OUTPUT_LIMIT_MIB * MEBIBYTE
ASSEMBLY_LIMIT = ASSEMBLY_LIMIT_MIB * MEBIBYTE
EXPORT_FILENAME_FORMAT = "cpp-scratch_%y%m%d-%H%M%S.md"
CPP_EXPORT_FILENAME_FORMAT = "cpp-scratch_%y%m%d-%H%M%S.cpp"


def get_source_template() -> str:
    return TEMPLATE_SOURCE_PATH.read_text(encoding="utf-8")


def get_bitcalc_template() -> str:
    return BITCALC_TEMPLATE_PATH.read_text(encoding="utf-8")


@dataclass(frozen=True)
class IncludeReference:
    category: str
    name: str
    description: str


@lru_cache(maxsize=1)
def get_include_references() -> tuple[IncludeReference, ...]:
    entries = []
    names = set()
    with INCLUDES_CSV_PATH.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ["category", "include", "description"]:
            raise ValueError(f"{INCLUDES_CSV_PATH}: expected category,include,description")
        for row in reader:
            category, name, description = row["category"], row["include"], row["description"]
            if (None in row or category not in INCLUDE_CATEGORIES or name is None
                    or not re.fullmatch(r"[A-Za-z0-9_.+-]+(?:/[A-Za-z0-9_.+-]+)*", name)
                    or name in names or not description or len(description) > MAX_INCLUDE_DESCRIPTION):
                raise ValueError(f"{INCLUDES_CSV_PATH}:{reader.line_num}: invalid include reference")
            names.add(name)
            entries.append(IncludeReference(category, name, description))
    return tuple(entries)


class Style(Enum):
    NORMAL = auto()
    HEADER_INACTIVE = auto()
    HEADER_ACTIVE = auto()
    HEADER_DISABLED_ACTIVE = auto()
    GUTTER_ACTIVE = auto()
    GUTTER_INACTIVE = auto()
    STATUS_BAR = auto()
    MENU_INACTIVE = auto()
    MENU_ACTIVE = auto()
    OVERFLOW_SOFT = auto()
    OVERFLOW_STRONG = auto()
    SUCCESS = auto()
    ERROR = auto()
    BIT_ZERO = auto()
    BIT_ONE = auto()
    BIT_ZERO_SELECTED = auto()
    BIT_ONE_SELECTED = auto()
    CONTENT = auto()
    COMMENT = auto()
    KEYWORD = auto()
    TYPE = auto()
    STRING = auto()
    SEMICOLON = auto()
    MATCHING_BRACKET = auto()
    STATUS_SUCCESS = auto()
    STATUS_ERROR = auto()
    STATUS_WARNING = auto()
    DIRECTIVE = auto()
    PARENTHESIS = auto()
    BRACE = auto()
    ASM_COMMENT = auto()
    ERROR_LINE = auto()
    RUN_ACTIVE = auto()
    RESET_ACTIVE = auto()
    CLEAR_ACTIVE = auto()
    RESIZE_BUTTON_ACTIVE = auto()
    RESIZE_BUTTON_INACTIVE = auto()
    MIRROR_ENABLED = auto()
    SELECTION = auto()


class Color(Enum):
    # Terminal palette indices ordered by 256-, 16-, and 8-color support.
    DEFAULT = (-1, -1, -1)
    WHITE = (231, 15, 7)
    CONTENT = (250, 8, 7)
    PANE_ACTIVE = (236, 8, 0)
    PANE_INACTIVE = (234, 0, 0)
    GUTTER_TEXT = (250, 7, 7)
    DISABLED_TEXT = (245, 7, 7)
    STATUS_TEXT = (243, 7, 7)
    OVERFLOW_SOFT = (247, 7, 7)
    OVERFLOW_STRONG = (240, 8, 7)
    GREEN = (2, 2, 2)
    RED = (1, 1, 1)
    ERROR_BACKGROUND = (52, 1, 1)
    TYPE = (153, 14, 6)
    STRING = (150, 10, 3)
    SUCCESS_BACKGROUND = (22, 2, 2)
    WARNING_BACKGROUND = (172, 3, 3)
    MAGENTA = (5, 5, 5)
    CYAN = (6, 6, 6)
    YELLOW = (3, 3, 3)
    SELECTION_BACKGROUND = (24, 4, 0)

    def index(self, colors: int) -> int:
        indexed, extended, basic = self.value
        if colors >= 256:
            return indexed
        return extended if colors >= 16 else basic


@dataclass(frozen=True)
class Appearance:
    foreground: Color = Color.DEFAULT
    background: Color = Color.DEFAULT
    bold: bool = False
    dim_fallback: bool = False


APPEARANCES = {
    Style.NORMAL: Appearance(),
    Style.HEADER_ACTIVE: Appearance(Color.WHITE, Color.PANE_ACTIVE, bold=True),
    Style.HEADER_INACTIVE: Appearance(Color.DISABLED_TEXT, Color.PANE_INACTIVE, dim_fallback=True),
    Style.HEADER_DISABLED_ACTIVE: Appearance(Color.DISABLED_TEXT, Color.PANE_ACTIVE, dim_fallback=True),
    Style.GUTTER_ACTIVE: Appearance(Color.GUTTER_TEXT, Color.PANE_ACTIVE),
    Style.GUTTER_INACTIVE: Appearance(Color.DISABLED_TEXT, Color.PANE_INACTIVE, dim_fallback=True),
    Style.STATUS_BAR: Appearance(Color.STATUS_TEXT, Color.PANE_ACTIVE, dim_fallback=True),
    Style.MENU_ACTIVE: Appearance(Color.WHITE, bold=True),
    Style.MENU_INACTIVE: Appearance(Color.DISABLED_TEXT, dim_fallback=True),
    Style.OVERFLOW_SOFT: Appearance(Color.OVERFLOW_SOFT),
    Style.OVERFLOW_STRONG: Appearance(Color.OVERFLOW_STRONG, dim_fallback=True),
    Style.DIRECTIVE: Appearance(Color.MAGENTA, dim_fallback=True),
    Style.PARENTHESIS: Appearance(Color.CYAN, bold=True, dim_fallback=True),
    Style.BRACE: Appearance(Color.YELLOW, bold=True, dim_fallback=True),
    Style.ASM_COMMENT: Appearance(Color.DISABLED_TEXT, dim_fallback=True),
    Style.ERROR_LINE: Appearance(Color.WHITE, Color.ERROR_BACKGROUND),
    Style.RUN_ACTIVE: Appearance(Color.GREEN, Color.PANE_ACTIVE, bold=True),
    Style.RESET_ACTIVE: Appearance(Color.YELLOW, Color.PANE_ACTIVE, bold=True),
    Style.CLEAR_ACTIVE: Appearance(Color.RED, Color.PANE_ACTIVE, bold=True),
    Style.RESIZE_BUTTON_ACTIVE: Appearance(Color.WHITE, Color.PANE_ACTIVE, bold=True),
    Style.RESIZE_BUTTON_INACTIVE: Appearance(Color.DISABLED_TEXT, Color.PANE_INACTIVE, bold=True, dim_fallback=True),
    Style.MIRROR_ENABLED: Appearance(Color.YELLOW, Color.PANE_ACTIVE, bold=True),
    Style.SELECTION: Appearance(Color.WHITE, Color.SELECTION_BACKGROUND),
    Style.SUCCESS: Appearance(Color.GREEN, bold=True),
    Style.ERROR: Appearance(Color.RED, bold=True),
    Style.BIT_ZERO: Appearance(Color.DISABLED_TEXT, dim_fallback=True),
    Style.BIT_ONE: Appearance(Color.WHITE, bold=True),
    Style.BIT_ZERO_SELECTED: Appearance(
        Color.DISABLED_TEXT, Color.SELECTION_BACKGROUND, dim_fallback=True,
    ),
    Style.BIT_ONE_SELECTED: Appearance(Color.WHITE, Color.SELECTION_BACKGROUND, bold=True),
    Style.CONTENT: Appearance(Color.CONTENT),
    Style.COMMENT: Appearance(Color.DISABLED_TEXT, dim_fallback=True),
    Style.KEYWORD: Appearance(Color.YELLOW, bold=True, dim_fallback=True),
    Style.TYPE: Appearance(Color.TYPE, bold=True, dim_fallback=True),
    Style.STRING: Appearance(Color.STRING, dim_fallback=True),
    Style.SEMICOLON: Appearance(Color.WHITE, bold=True),
    Style.MATCHING_BRACKET: Appearance(Color.WHITE, bold=True),
    Style.STATUS_SUCCESS: Appearance(Color.WHITE, Color.SUCCESS_BACKGROUND, bold=True),
    Style.STATUS_ERROR: Appearance(Color.WHITE, Color.ERROR_BACKGROUND, bold=True),
    Style.STATUS_WARNING: Appearance(Color.WHITE, Color.WARNING_BACKGROUND, bold=True),
}
