"""Translate POSIX terminal input and commit each complete frame through curses."""

import curses
import re
from collections import deque
from contextlib import contextmanager

from config.settings import APPEARANCES, ESCAPE_DELAY_MS, INPUT_POLL_MS, Style
from terminal_kernel.clipboard_posix import PosixClipboard
from terminal_kernel.text import fit_row
from terminal_kernel.types import Click, Key, Wheel

SPECIAL_KEYS = {
    curses.KEY_UP: "up", curses.KEY_DOWN: "down", curses.KEY_LEFT: "left",
    curses.KEY_RIGHT: "right", curses.KEY_HOME: "home", curses.KEY_END: "end",
    curses.KEY_PPAGE: "page_up", curses.KEY_NPAGE: "page_down",
    curses.KEY_BACKSPACE: "backspace", curses.KEY_DC: "delete",
    curses.KEY_RESIZE: "resize", curses.KEY_ENTER: "enter",
    curses.KEY_F1: "footer_help", curses.KEY_F2: "footer_options", curses.KEY_F3: "footer_info",
    curses.KEY_F5: "run", curses.KEY_F10: "quit",
}
for key_code, action in (
    (getattr(curses, "KEY_SLEFT", None), "shift_left"),
    (getattr(curses, "KEY_SRIGHT", None), "shift_right"),
    (getattr(curses, "KEY_SR", None), "shift_up"),
    (getattr(curses, "KEY_SF", None), "shift_down"),
):
    if key_code is not None:
        SPECIAL_KEYS[key_code] = action
ALT_ARROW_NAMES = {
    b"kUP3": "focus_up", b"kDN3": "focus_down", b"kLFT3": "focus_left", b"kRIT3": "focus_right",
    b"kUP4": "resize_alt_up", b"kDN4": "resize_alt_down", b"kLFT4": "resize_alt_left", b"kRIT4": "resize_alt_right",
    b"kUP6": "resize_ctrl_up", b"kDN6": "resize_ctrl_down", b"kLFT6": "resize_ctrl_left", b"kRIT6": "resize_ctrl_right",
}
ALT_ARROW_KEYS = {
    curses.KEY_UP: "focus_up", curses.KEY_DOWN: "focus_down",
    curses.KEY_LEFT: "focus_left", curses.KEY_RIGHT: "focus_right",
}
ESCAPE_SHORTCUTS = {
    "[1;3A": "focus_up", "[1;3B": "focus_down", "[1;3C": "focus_right", "[1;3D": "focus_left",
    "[1;4A": "resize_alt_up", "[1;4B": "resize_alt_down", "[1;4C": "resize_alt_right", "[1;4D": "resize_alt_left",
    "[1;6A": "resize_ctrl_up", "[1;6B": "resize_ctrl_down", "[1;6C": "resize_ctrl_right", "[1;6D": "resize_ctrl_left",
    "[1;2A": "shift_up", "[1;2B": "shift_down", "[1;2C": "shift_right", "[1;2D": "shift_left",
    "\t": None, "[9;3u": None, "[27;3;9~": None,
    "\x18": "cut", "[120;7u": "cut", "[27;7;120~": "cut",
    "\x03": "copy", "[99;7u": "copy", "[27;7;99~": "copy",
    "\x16": "paste", "[118;7u": "paste", "[27;7;118~": "paste",
}
MOUSE_DOUBLE_CLICK = getattr(curses, "BUTTON1_DOUBLE_CLICKED", 0)
MOUSE_CLICK = getattr(curses, "BUTTON1_CLICKED", 0)
WHEEL_UP = getattr(curses, "BUTTON4_PRESSED", 0)
WHEEL_DOWN = getattr(curses, "BUTTON5_PRESSED", 0)
CONTROL_KEYS = {
    "\t": "tab", "\r": "enter", "\n": "enter", "\x08": "backspace",
    "\x7f": "backspace", "\x1a": "undo", "\x19": "redo", "\x03": "quit",
}
MODIFIED_ARROW_ACTIONS = {
    (4, "A"): "resize_alt_up", (4, "B"): "resize_alt_down",
    (4, "C"): "resize_alt_right", (4, "D"): "resize_alt_left",
    (6, "A"): "resize_ctrl_up", (6, "B"): "resize_ctrl_down",
    (6, "C"): "resize_ctrl_right", (6, "D"): "resize_ctrl_left",
}


@contextmanager
def open_terminal():
    window = curses.initscr()
    try:
        curses.noecho()
        curses.raw()
        window.keypad(True)
        window.timeout(INPUT_POLL_MS)
        if hasattr(curses, "set_escdelay"):
            curses.set_escdelay(ESCAPE_DELAY_MS)
        if hasattr(curses, "mousemask"):
            curses.mousemask(MOUSE_CLICK | MOUSE_DOUBLE_CLICK | WHEEL_UP | WHEEL_DOWN)
        yield PosixTerminal(window, initialize_styles())
    finally:
        window.keypad(False)
        curses.noraw()
        curses.echo()
        curses.endwin()


def initialize_styles() -> dict[object, int]:
    colors, default_colors = start_palette()
    styles = {}
    pair_index = 1
    for style, appearance in APPEARANCES.items():
        attributes = curses.A_BOLD if appearance.bold else curses.A_NORMAL
        foreground = appearance.foreground.index(colors)
        background = appearance.background.index(colors)
        pair = color_attributes(pair_index, foreground, background, default_colors) if colors else None
        pair_index += 1
        if appearance.dim_fallback and (colors < 256 or pair is None):
            attributes |= curses.A_DIM
        base = attributes | (pair or 0)
        styles[style] = base
        # Keep the semantic style in the frame; tone is an independent terminal attribute.
        for level, brightness in ((1, 0.66), (2, 0.33)):
            dim_pair = pair
            if colors >= 256 and foreground >= 0:
                dim_foreground = blend_palette_color(foreground, background, brightness)
                dim_pair = color_attributes(pair_index, dim_foreground, background, default_colors)
                pair_index += 1
            styles[(style, level)] = (attributes | curses.A_DIM) | (dim_pair or 0)
    return styles


def start_palette() -> tuple[int, bool]:
    if not curses.has_colors():
        return 0, False
    curses.start_color()
    try:
        curses.use_default_colors()
    except curses.error:
        return curses.COLORS, False
    return curses.COLORS, True


def color_attributes(index: int, foreground: int, background: int, default_colors: bool) -> int | None:
    if foreground == background == -1:
        return 0
    if not default_colors:
        foreground = curses.COLOR_WHITE if foreground == -1 else foreground
        background = curses.COLOR_BLACK if background == -1 else background
    try:
        curses.init_pair(index, foreground, background)
    except curses.error:
        return None
    return curses.color_pair(index)


def blend_palette_color(foreground: int, background: int, brightness: float) -> int:
    """Blend an xterm foreground toward its background and retain its hue."""
    source = palette_rgb(foreground)
    target = palette_rgb(background)
    blended = tuple(round(target[index] + (source[index] - target[index]) * brightness) for index in range(3))
    return min(range(256), key=lambda index: sum((left - right) ** 2 for left, right in zip(palette_rgb(index), blended)))


def palette_rgb(index: int) -> tuple[int, int, int]:
    if index < 0:
        return (0, 0, 0)
    if index < 16:
        return ((0, 0, 0), (128, 0, 0), (0, 128, 0), (128, 128, 0),
                (0, 0, 128), (128, 0, 128), (0, 128, 128), (192, 192, 192),
                (128, 128, 128), (255, 0, 0), (0, 255, 0), (255, 255, 0),
                (0, 0, 255), (255, 0, 255), (0, 255, 255), (255, 255, 255))[index]
    if index < 232:
        value = index - 16
        levels = (0, 95, 135, 175, 215, 255)
        return tuple(levels[(value // (36 ** component)) % 6] for component in (2, 1, 0))
    value = 8 + (index - 232) * 10
    return (value, value, value)


class PosixTerminal:
    def __init__(self, window, styles):
        self.window = window
        self.styles = styles
        self.clipboard = PosixClipboard()
        self._previous = None
        self._cursor_visible = None
        self._input = deque()

    def size(self) -> tuple[int, int]:
        return self.window.getmaxyx()

    def copy_to_clipboard(self, text: str) -> None:
        self.clipboard.copy(text)

    @property
    def can_paste_from_clipboard(self) -> bool:
        return self.clipboard.can_paste

    def paste_from_clipboard(self) -> str | None:
        return self.clipboard.paste()

    def read_input(self) -> str | int | None:
        if self._input:
            return self._input.popleft()
        try:
            return self.window.get_wch()
        except curses.error:
            return None

    def poll(self) -> Key | Click | Wheel | None:
        value = self.read_input()
        if value == "\x1b":
            return self.read_escape_shortcut()
        if value is None:
            return None
        if value == curses.KEY_MOUSE:
            return read_mouse()
        if isinstance(value, int):
            action = SPECIAL_KEYS.get(value)
            if action is None:
                action = ALT_ARROW_NAMES.get(curses.keyname(value))
            if action == "resize":
                self._previous = None
            return Key(action) if action else None
        if value in CONTROL_KEYS:
            return Key(CONTROL_KEYS[value])
        return Key("text", value) if value.isprintable() else None

    def read_escape_shortcut(self) -> Key | None:
        value = self.read_input()
        if value is None:
            return Key("escape")
        if isinstance(value, int) and value in ALT_ARROW_KEYS:
            return Key(ALT_ARROW_KEYS[value])
        # Some terminals encode Alt as a second ESC before a modified CSI key.
        if value == "\x1b":
            value = self.read_input()
            if value is None:
                return Key("escape")
        suffix = ""
        consumed = []
        while value is not None:
            consumed.append(value)
            if not isinstance(value, str):
                break
            suffix += value
            if suffix in ESCAPE_SHORTCUTS:
                action = ESCAPE_SHORTCUTS[suffix]
                return Key(action) if action else None
            action = decode_modified_arrow(suffix)
            if action is not None:
                return Key(action)
            if not any(pattern.startswith(suffix) for pattern in ESCAPE_SHORTCUTS) and not is_modified_arrow_prefix(suffix):
                break
            value = self.read_input()
        self._input.extendleft(reversed(consumed))
        return None

    def present(self, frame) -> None:
        if frame == self._previous or self.size() != (frame.height, frame.width):
            return
        previous = self._previous
        redraw = previous is None or (previous.height, previous.width) != (frame.height, frame.width)
        if redraw:
            self.window.erase()
        for index, row in enumerate(frame.rows):
            if redraw or row != previous.rows[index]:
                width = frame.width - int(index == frame.height - 1)
                self.stage_row(index, row, width)
        self.stage_cursor(frame.cursor)
        self.window.noutrefresh()
        curses.doupdate()
        self._previous = frame

    def stage_row(self, index, row, width: int) -> None:
        column = 0
        for span in fit_row(row, width):
            attributes = self.styles.get((span.style, span.dim), self.styles[span.style])
            self.window.addstr(index, column, span.text, attributes)
            column += len(span.text)

    def stage_cursor(self, cursor) -> None:
        visible = cursor is not None
        if self._cursor_visible != visible:
            try:
                curses.curs_set(int(visible))
            except curses.error:
                pass
            self.window.leaveok(not visible)
            self._cursor_visible = visible
        if cursor is not None:
            self.window.move(cursor.row, cursor.column)


def read_mouse() -> Click | Wheel | None:
    try:
        _, column, row, _, buttons = curses.getmouse()
    except curses.error:
        return None
    if buttons & WHEEL_UP:
        return Wheel(row, column, -1)
    if buttons & WHEEL_DOWN:
        return Wheel(row, column, 1)
    if buttons & MOUSE_DOUBLE_CLICK:
        return Click(row, column, double=True)
    if buttons & MOUSE_CLICK:
        return Click(row, column)
    return None


def decode_modified_arrow(suffix: str) -> str | None:
    """Decode CSI arrow variants whose modifier parameter is not in terminfo."""
    match = re.fullmatch(r"\[\d+;([0-9]+)(?:[;:]\d+)?([ABCD])", suffix)
    if match is None:
        return None
    return MODIFIED_ARROW_ACTIONS.get((int(match.group(1)), match.group(2)))


def is_modified_arrow_prefix(suffix: str) -> bool:
    """Keep reading a CSI sequence while its modifier parameters are incomplete."""
    return re.fullmatch(r"\[\d+(?:[;:]\d*)*", suffix) is not None
