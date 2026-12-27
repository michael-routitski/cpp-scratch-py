"""Define the scratchpad's shared settings, display roles, and terminal palette."""

from dataclasses import dataclass
from enum import Enum, auto

MIN_TERMINAL_WIDTH = 40
MIN_TERMINAL_HEIGHT = 12
SOURCE_WIDTH_PERCENT = 60
MIN_OUTPUT_HEIGHT = 3
MIN_LINE_NUMBER_DIGITS = 2
TAB_WIDTH = 4
WHEEL_LINES = 3
INPUT_POLL_MS = 35
ESCAPE_DELAY_MS = 25
PATH_GUTTER = " > "

SHORTCUTS = (
    "F5 Run | Alt+Arrows Focus | F10/Ctrl+C Quit | Ctrl+Alt+X/C/V Cut/Copy/Paste | "
    "F2 Indent | Ctrl+Z Undo | Ctrl+Y Redo | Enter/Space Select | Enter Save path | "
    "Arrows/Home/End/PgUp/PgDn Navigate | Backspace/Del Delete text"
)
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
    DIRECTIVE = auto()
    PARENTHESIS = auto()
    BRACE = auto()


class Color(Enum):
    # Terminal palette indices ordered by 256-, 16-, and 8-color support.
    DEFAULT = (-1, -1, -1)
    WHITE = (231, 15, 7)
    PANE_ACTIVE = (236, 8, 0)
    PANE_INACTIVE = (234, 0, 0)
    GUTTER_TEXT = (250, 7, 7)
    DISABLED_TEXT = (245, 7, 7)
    STATUS_TEXT = (243, 7, 7)
    OVERFLOW_SOFT = (247, 7, 7)
    OVERFLOW_STRONG = (240, 8, 7)
    GREEN = (2, 2, 2)
    RED = (1, 1, 1)
    MAGENTA = (5, 5, 5)
    CYAN = (6, 6, 6)
    YELLOW = (3, 3, 3)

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
    Style.GUTTER_INACTIVE: Appearance(Color.GUTTER_TEXT, Color.PANE_INACTIVE),
    Style.STATUS_BAR: Appearance(Color.STATUS_TEXT, Color.PANE_ACTIVE, dim_fallback=True),
    Style.MENU_ACTIVE: Appearance(Color.WHITE, bold=True),
    Style.MENU_INACTIVE: Appearance(Color.DISABLED_TEXT, dim_fallback=True),
    Style.OVERFLOW_SOFT: Appearance(Color.OVERFLOW_SOFT),
    Style.OVERFLOW_STRONG: Appearance(Color.OVERFLOW_STRONG, dim_fallback=True),
    Style.DIRECTIVE: Appearance(Color.MAGENTA),
    Style.PARENTHESIS: Appearance(Color.CYAN, bold=True),
    Style.BRACE: Appearance(Color.YELLOW, bold=True),
    Style.SUCCESS: Appearance(Color.GREEN, bold=True),
    Style.ERROR: Appearance(Color.RED, bold=True),
}
