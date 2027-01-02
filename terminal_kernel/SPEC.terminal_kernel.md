# Terminal kernel specification

## Overview

`terminal_kernel` defines platform-neutral input events, styled spans and complete frames, and contains the POSIX curses adapter that translates input and presents frames. Curses details must not leak outside `terminal_posix.py`.

The POSIX clipboard helper discovers `xclip`, `wl-copy` and `wl-paste` once when the terminal adapter starts and caches their resolved paths. Prefer `xclip` for copy and paste, then the Wayland utilities, then OSC 52 for copy. Do not probe again during clipboard actions. Runtime failures may fall through to other cached candidates; clipboard failure must not disrupt the curses session. `terminal_posix.py` exposes read/write operations and the application uses only that terminal interface. OSC 52 is copy-only.

## Frame and text representation

`types.py` defines semantic styles, spans with independent overflow tone metadata, control/event types, cursor and `TerminalFrame`. `text.py` expands tabs, represents non-ASCII text as printable ASCII escapes, measures cells and clips/pads spans without losing style or overflow tone. Never modify underlying source, result or export data while preparing display cells.

## Input and physical rendering

`terminal_posix.py` owns curses setup/teardown, keypad mode, no-echo/raw input, resize, mouse click/double-click/wheel, cursor and color-pair handling. Translate F1/F2/F3 footer modes, F5 Run, F10/Ctrl+C quit, Tab, Shift+Arrows, Alt+Arrows, Shift+Alt/Ctrl+Arrows and Ctrl+Alt+X/C/V into neutral events. Support terminfo and common modified CSI/escape sequences where terminals provide them. Mouse support is conditional on terminal capabilities.

Stage a fully composed frame on a curses virtual surface, using changed rows/spans where possible, then call `noutrefresh()` and `doupdate()` once for each presented frame. Identical frames require no commit; cursor-only moves require no text rewrite. Use full invalidation on initialization/resize/recovery, never clear and redraw the physical screen for ordinary typing. Stage the cursor in the same frame, safely reserve the terminal's bottom-right cell if needed, and always restore terminal state on exit.

Translate semantic palette roles to 256-, 16- or 8-color terminals with legible fallbacks. For overflow, preserve original foreground hue and background while applying 66%/33% foreground tones, interpolating gutter numbers toward the gutter background so they do not become darker than it. Actual appearance depends on the terminal palette.

Enable bracketed paste while curses is active and disable it during terminal cleanup. Parse each bracketed paste as one `paste_text` event containing the complete text payload, including line breaks, so fast terminal-native paste does not become a series of redraw-triggering character events. `terminal_input.py` owns control-mode and escape-sequence parsing; `terminal_posix.py` owns curses input and event mapping.
