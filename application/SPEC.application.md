# Application specification

## Overview

`application` coordinates startup, workers, capability models, spatial layout, input routing and composition of complete platform-neutral frames. It owns shared navigation, pane sizing and viewport behavior; capability-specific content belongs to the corresponding indexed specification.

## Startup and orchestration

`startup.py` accepts `scpp [--mirror] [cpp_file]`, including `scpp file.cpp --mirror`. The optional path must name a readable regular UTF-8 file with a supplied `.cpp` suffix. Resolve relative paths from the launch directory and expand `~`; paths with spaces are supported when quoted by the shell. Validate and read before initializing curses; reject invalid extensions, missing, non-regular, unreadable or invalid UTF-8 files with a concise error and nonzero exit. An explicit file supersedes restored source and the template without an undo entry. Without `--mirror`, load an editable copy without overwriting the input on edits or Run. With it, connect the existing mirror, show its path, and use its normal read-only and external-change behavior. Restore the terminal and report a failed connection. Ignore `--mirror` without a file. Restore layout regardless of source choice.

`app.py` coordinates discovery, one background compile/run job at a time (Source or Bit Calc), the shared application clipboard, source snapshots, result publication, mirror polling, pending mirror reruns, persistence, export snapshots and quit/cancellation. Calculator jobs publish only to calculator state, never to Source/Assembly/Output. Preserve pending mirror reruns while calculator is busy. Keep the last completed result visible while a run is in progress and publish its command, annotated assembly, status and output as one coherent result. Only the main thread changes UI state or calls the terminal. Leave editing and quit responsive while discovery or compilation runs.

## Layout and focus

Source and Assembly are the upper pair with headers at row 0; Output and Tools are the middle pair; the Tools title and tool controls share one header row, with the Tools body starting beside Output status; Mirror and Export are the bottom pair, left and right respectively. A modal footer occupies the last row. Start with a 50/50 width split, giving the right side an odd extra column. Three bottom rows are reserved for the two-row Mirror/Export pair and one-row footer. Take one third of remaining rows, rounded down and at least three, for the middle pair; use the rest for the top pair. Below 40 columns or 12 rows display a clipped ASCII resize notice and retain resize and quit input. Preserve state and clamp offsets through resize.

One shared vertical divider gives Source, Output and Mirror equal widths and Assembly, Tools and Export equal widths. Shift+Alt/Ctrl+Left/Right moves it by four columns. The left side never becomes narrower than 50%; the right side retains its gutter plus eight content columns. Shift+Alt/Ctrl+Up/Down moves the shared horizontal boundary between the top and middle pairs by one row; bottom panes are fixed vertically and ignore vertical resize. Retain at least a header and one content row per top/middle pane. Assembly `<` and `>` and Tools `^` and `v` invoke the same resize actions. Double-click `>` moves to maximum left width, `<` recenters a divider right of center, `^` equalizes top and middle allocation, and `v` minimizes the middle panes. Persist accepted shared boundaries as specified in [persistence](../persistence/SPEC.persistence.md).

Each main pane has `[M]` one cell from its right edge. Clicking it shows only that pane across the full terminal, changes the toggle to `[X]`, and hides compiler/footer rows and boundary controls. Escape or `[X]` restores the exact previous layout. Maximization is transient, never changes persisted sizing, and ignores focus navigation and resize actions while active.

Initially focus Source. Alt+Left/Right moves within each row; Alt+Down maps Source to Output, Assembly to Tools, Output to Mirror and Tools to Export. Alt+Up reverses the relationship, restoring the last active middle pane when leaving the bottom row. Skip unavailable control rows. A click transfers focus and positions the caret where appropriate; the wheel scrolls the pane under the pointer by three lines without changing focus or the source caret. Resume caret tracking on source editing or movement. Hide the caret when wheel scrolling moves it offscreen.

F1 toggles help, F2 selects compiler options, and F3 toggles the application-path footer. F1/F3 repeated return to compiler options, the default. Source Tab inserts a literal tab; Tools Tab cycles body and toolbar focus; in Bit Calc, Tab cycles memory, code and toolbar, while a clicked decimal register field gets temporary keyboard focus. F5 runs the calculator when its tool has focus, otherwise Source; F10 and Ctrl+C quit. Shift+Arrows select source; Ctrl+Alt+X/C/V cut/copy/paste. Source and the Includes tool support Ctrl+Z/Y for Source; Bit Calc code has independent history and shares the application clipboard. Terminal-native bracketed paste is delivered as one complete insertion to the focused editable field, including Mirror and Export paths. Route controls, clicks, wheel, resize and maximize hit regions through `input_router.py`; clip control rows horizontally while keeping focused controls reachable.

## Frame composition and overflow

`screen.py` builds a full `TerminalFrame` including styled padding, pane headers, numbered gutters, hit regions and cursor. Tools composes mode-specific body and hit regions, including the expression caret; its controls share the Tools header row. Source, Assembly, Output and Tools have fixed, 1-based gutters of at least two digits plus a space on either side; align header titles with their content columns. Active headers and gutters use the active dark grey, inactive use the darker grey; inactive header and line-number text use disabled-control foreground. Use printable ASCII decorations, expand tabs, represent non-ASCII content as ASCII escapes without altering stored data, and clip unwrapped headers, commands and footer text.

The fixed-background footer uses inactive-header background and shows a single compiler/options row, help, or application path. For overflow above or below any scrollable body, apply 33% foreground brightness at the nearest edge and 66% on its neighbor; stronger wins when edges overlap. Retain each span's syntax color, style and background. Apply matching gutter tones interpolated between normal line-number foreground and gutter background, never darker than that background. Recalculate on scrolling, edits, results and resizing. `viewport.py` caches rows without changing stored or exported content.

Compose before presentation; reuse unchanged rows and commit at most once per presented frame. The terminal backend owns physical rendering and cursor staging; see [terminal kernel](../terminal_kernel/SPEC.terminal_kernel.md).

## Files

- `startup.py`: command-line parsing, validation, source application and mirror startup.
- `app.py`: event loop, capability coordination, job lifecycle and result publishing.
- `clipboard.py`: shared in-app text and terminal clipboard coordination.
- `layout.py`: pane rectangles, responsive widths, shared divider positions and maximized geometry.
- `input_router.py`: focus navigation and conversion of terminal events and hit regions to actions.
- `screen.py`: compose pane rows, headers, gutters, footer, cursor and hit regions.
- `control_rows.py`: clip and scroll header controls and provide actionable hit ranges.
- `viewport.py`: independent scroll offsets, cached display rows and overflow tone levels.

- `actions.py`: dispatch application actions, including mode-specific tools and Source controls.
- `screen_parts.py`: shared frame hit regions, header, gutter and control rendering.
