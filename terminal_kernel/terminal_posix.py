"""Translate POSIX terminal input and commit each complete frame through curses."""

import curses
from collections import deque
from contextlib import contextmanager

from terminal_kernel.text import fit_row
from terminal_kernel.types import Click, Key, Style, Wheel

SPECIAL_KEYS = {
    curses.KEY_UP: "up", curses.KEY_DOWN: "down", curses.KEY_LEFT: "left",
    curses.KEY_RIGHT: "right", curses.KEY_HOME: "home", curses.KEY_END: "end",
    curses.KEY_PPAGE: "page_up", curses.KEY_NPAGE: "page_down",
    curses.KEY_BACKSPACE: "backspace", curses.KEY_DC: "delete",
    curses.KEY_RESIZE: "resize", curses.KEY_ENTER: "enter",
    curses.KEY_F2: "indent", curses.KEY_F5: "run", curses.KEY_F6: "focus_next",
    curses.KEY_F18: "focus_previous", curses.KEY_F10: "quit",
}
ESCAPE_SHORTCUTS = {
    "\t": "focus_next", "[9;3u": "focus_next", "[27;3;9~": "focus_next",
    "\x1b[Z": "focus_previous", "[9;4u": "focus_previous", "[27;4;9~": "focus_previous",
    "\x18": "cut", "[120;7u": "cut", "[27;7;120~": "cut",
    "\x03": "copy", "[99;7u": "copy", "[27;7;99~": "copy",
    "\x16": "paste", "[118;7u": "paste", "[27;7;118~": "paste",
}
MOUSE_CLICK = curses.BUTTON1_CLICKED | curses.BUTTON1_DOUBLE_CLICKED
WHEEL_UP = getattr(curses, "BUTTON4_PRESSED", 0)
WHEEL_DOWN = getattr(curses, "BUTTON5_PRESSED", 0)
CONTROL_KEYS = {
    "\t": "tab", "\r": "enter", "\n": "enter", "\x08": "backspace",
    "\x7f": "backspace", "\x1a": "undo", "\x19": "redo", "\x03": "quit",
}


@contextmanager
def open_terminal():
    window = curses.initscr()
    try:
        curses.noecho()
        curses.raw()
        window.keypad(True)
        window.timeout(35)
        if hasattr(curses, "set_escdelay"):
            curses.set_escdelay(25)
        if hasattr(curses, "mousemask"):
            curses.mousemask(MOUSE_CLICK | WHEEL_UP | WHEEL_DOWN)
        yield PosixTerminal(window, initialize_styles())
    finally:
        window.keypad(False)
        curses.noraw()
        curses.echo()
        curses.endwin()


def initialize_styles() -> dict[Style, int]:
    styles = {
        Style.NORMAL: curses.A_NORMAL,
        Style.HEADER_INACTIVE: curses.A_DIM, Style.MENU_INACTIVE: curses.A_DIM,
        Style.HEADER_ACTIVE: curses.A_BOLD, Style.MENU_ACTIVE: curses.A_BOLD,
        Style.HEADER_DISABLED_ACTIVE: curses.A_DIM, Style.HEADER_DISABLED_INACTIVE: curses.A_DIM,
        Style.MENU_DISABLED: curses.A_DIM,
        Style.GUTTER_ACTIVE: curses.A_NORMAL, Style.GUTTER_INACTIVE: curses.A_NORMAL,
        Style.STATUS_BAR: curses.A_NORMAL,
        Style.DIRECTIVE: curses.A_NORMAL, Style.PARENTHESIS: curses.A_BOLD,
        Style.BRACE: curses.A_BOLD, Style.SUCCESS: curses.A_BOLD, Style.ERROR: curses.A_BOLD,
    }
    if not curses.has_colors():
        return styles
    curses.start_color()
    background = curses.COLOR_BLACK
    try:
        curses.use_default_colors()
        background = -1
    except curses.error:
        pass
    white = 231 if curses.COLORS >= 256 else 15 if curses.COLORS >= 16 else curses.COLOR_WHITE
    gray = 236 if curses.COLORS >= 256 else 8 if curses.COLORS >= 16 else curses.COLOR_BLACK
    inactive_gray = 234 if curses.COLORS >= 256 else curses.COLOR_BLACK
    dim_white = 250 if curses.COLORS >= 256 else curses.COLOR_WHITE
    disabled = 245 if curses.COLORS >= 256 else dim_white
    for style in (Style.HEADER_INACTIVE, Style.MENU_INACTIVE):
        styles[style] = curses.A_NORMAL
    if curses.COLORS >= 256:
        for style in (Style.HEADER_DISABLED_ACTIVE, Style.HEADER_DISABLED_INACTIVE, Style.MENU_DISABLED):
            styles[style] = curses.A_NORMAL
    palette = (
        (Style.HEADER_ACTIVE, white, gray),
        (Style.HEADER_INACTIVE, dim_white, inactive_gray),
        (Style.HEADER_DISABLED_ACTIVE, disabled, gray),
        (Style.HEADER_DISABLED_INACTIVE, disabled, inactive_gray),
        (Style.GUTTER_ACTIVE, dim_white, gray),
        (Style.GUTTER_INACTIVE, dim_white, inactive_gray),
        (Style.STATUS_BAR, dim_white, gray),
        (Style.MENU_ACTIVE, white, background),
        (Style.MENU_INACTIVE, dim_white, background),
        (Style.MENU_DISABLED, disabled, background),
        (Style.DIRECTIVE, curses.COLOR_MAGENTA, background),
        (Style.PARENTHESIS, curses.COLOR_CYAN, background),
        (Style.BRACE, curses.COLOR_YELLOW, background),
        (Style.SUCCESS, curses.COLOR_GREEN, background),
        (Style.ERROR, curses.COLOR_RED, background),
    )
    for index, (style, foreground, bg) in enumerate(palette, 1):
        try:
            curses.init_pair(index, foreground, bg)
        except curses.error:
            continue
        styles[style] |= curses.color_pair(index)
    return styles


class PosixTerminal:
    def __init__(self, window, styles):
        self.window = window
        self.styles = styles
        self._previous = None
        self._cursor_visible = None
        self._input = deque()

    def size(self) -> tuple[int, int]:
        return self.window.getmaxyx()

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
            if action == "resize":
                self._previous = None
            return Key(action) if action else None
        if value in CONTROL_KEYS:
            return Key(CONTROL_KEYS[value])
        return Key("text", value) if value.isprintable() else None

    def read_escape_shortcut(self) -> Key | None:
        value = self.read_input()
        if value == curses.KEY_BTAB:
            return Key("focus_previous")
        suffix = ""
        consumed = []
        while value is not None:
            consumed.append(value)
            if not isinstance(value, str):
                break
            suffix += value
            if suffix in ESCAPE_SHORTCUTS:
                return Key(ESCAPE_SHORTCUTS[suffix])
            if not any(pattern.startswith(suffix) for pattern in ESCAPE_SHORTCUTS):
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
            self.window.addstr(index, column, span.text, self.styles[span.style])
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
    if buttons & MOUSE_CLICK:
        return Click(row, column)
    return None
