"""Translate POSIX terminal input and commit each complete frame through curses."""

import curses
from contextlib import contextmanager

from terminal_kernel.text import fit_row
from terminal_kernel.types import Click, Key, Style

SPECIAL_KEYS = {
    curses.KEY_UP: "up", curses.KEY_DOWN: "down", curses.KEY_LEFT: "left",
    curses.KEY_RIGHT: "right", curses.KEY_HOME: "home", curses.KEY_END: "end",
    curses.KEY_PPAGE: "page_up", curses.KEY_NPAGE: "page_down",
    curses.KEY_BACKSPACE: "backspace", curses.KEY_DC: "delete",
    curses.KEY_RESIZE: "resize", curses.KEY_BTAB: "back_tab", curses.KEY_ENTER: "enter",
    curses.KEY_F2: "indent", curses.KEY_F5: "run", curses.KEY_F10: "quit",
}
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
            curses.mousemask(curses.BUTTON1_CLICKED | curses.BUTTON1_DOUBLE_CLICKED)
        yield PosixTerminal(window, initialize_styles())
    finally:
        window.keypad(False)
        curses.noraw()
        curses.echo()
        curses.endwin()


def initialize_styles() -> dict[Style, int]:
    styles = {
        Style.NORMAL: curses.A_NORMAL, Style.FOCUS: curses.A_REVERSE,
        Style.DISABLED: curses.A_DIM, Style.LABEL: curses.A_BOLD,
        Style.HEADER: curses.A_NORMAL, Style.HEADER_TITLE: curses.A_BOLD,
        Style.HEADER_TITLE_FOCUS: curses.A_BOLD | curses.A_UNDERLINE,
        Style.HEADER_FOCUS: curses.A_UNDERLINE,
        Style.HEADER_DISABLED: curses.A_DIM,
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
    palette = (
        ((Style.HEADER, Style.HEADER_TITLE, Style.HEADER_TITLE_FOCUS,
          Style.HEADER_FOCUS, Style.HEADER_DISABLED), white, gray),
        ((Style.LABEL,), white, background),
        ((Style.DIRECTIVE,), curses.COLOR_MAGENTA, background),
        ((Style.PARENTHESIS,), curses.COLOR_CYAN, background),
        ((Style.BRACE,), curses.COLOR_YELLOW, background),
        ((Style.SUCCESS,), curses.COLOR_GREEN, background),
        ((Style.ERROR,), curses.COLOR_RED, background),
    )
    for index, (roles, foreground, bg) in enumerate(palette, 1):
        try:
            curses.init_pair(index, foreground, bg)
        except curses.error:
            continue
        for style in roles:
            styles[style] |= curses.color_pair(index)
    return styles


class PosixTerminal:
    def __init__(self, window, styles):
        self.window = window
        self.styles = styles
        self._previous = None
        self._cursor_visible = None

    def size(self) -> tuple[int, int]:
        return self.window.getmaxyx()

    def poll(self) -> Key | Click | None:
        try:
            value = self.window.get_wch()
        except curses.error:
            return None
        if value == curses.KEY_MOUSE:
            return read_click()
        if isinstance(value, int):
            action = SPECIAL_KEYS.get(value)
            if action == "resize":
                self._previous = None
            return Key(action) if action else None
        if value in CONTROL_KEYS:
            return Key(CONTROL_KEYS[value])
        return Key("text", value) if value.isprintable() else None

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


def read_click() -> Click | None:
    try:
        _, column, row, _, buttons = curses.getmouse()
    except curses.error:
        return None
    if buttons & (curses.BUTTON1_CLICKED | curses.BUTTON1_DOUBLE_CLICKED):
        return Click(row, column)
    return None
