# Terminal kernel specification

## Overview

`terminal_kernel` defines platform-neutral input events, styled spans and complete frames, and contains the POSIX curses adapter that translates input and presents frames. Curses details must not leak outside `terminal_posix.py`.

The POSIX adapter also provides system clipboard publishing for text actions: use `xclip` when installed, then `wl-copy`, then OSC 52 through the active terminal. Keep process probing and invocation inside the POSIX clipboard helper; `terminal_posix.py` exposes the capability and the UI calls only that terminal interface. Clipboard failure must not disrupt the curses session.

## Frame and text representation

`types.py` defines semantic styles, spans with independent overflow tone metadata, control/event types, cursor and `TerminalFrame`. `text.py` expands tabs, represents non-ASCII text as printable ASCII escapes, measures cells and clips/pads spans without losing style or overflow tone. Never modify underlying source, result or export data while preparing display cells.

## Input and physical rendering

`terminal_posix.py` owns curses setup/teardown, keypad mode, no-echo/raw input, resize, mouse click/double-click/wheel, cursor and color-pair handling. Translate F1/F2/F3 footer modes, F5 Run, F10/Ctrl+C quit, Tab, Shift+Arrows, Alt+Arrows, Shift+Alt/Ctrl+Arrows and Ctrl+Alt+X/C/V into neutral events. Support terminfo and common modified CSI/escape sequences where terminals provide them. Mouse support is conditional on terminal capabilities.

Stage a fully composed frame on a curses virtual surface, using changed rows/spans where possible, then call `noutrefresh()` and `doupdate()` once for each presented frame. Identical frames require no commit; cursor-only moves require no text rewrite. Use full invalidation on initialization/resize/recovery, never clear and redraw the physical screen for ordinary typing. Stage the cursor in the same frame, safely reserve the terminal's bottom-right cell if needed, and always restore terminal state on exit.

Translate semantic palette roles to 256-, 16- or 8-color terminals with legible fallbacks. For overflow, preserve original foreground hue and background while applying 66%/33% foreground tones, interpolating gutter numbers toward the gutter background so they do not become darker than it. Actual appearance depends on the terminal palette.
