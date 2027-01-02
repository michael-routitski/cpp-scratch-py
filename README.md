# cpp-scratch-py

A terminal scratchpad for compiling and running small C++ programs, inspecting their assembly, and saving experiments as Markdown.

Inspired by **Compiler Explorer** (https://godbolt.org/)

Created to satify the need to run similar tool in the local terminal with locally installed build toolchains.

## Screenshot
<img width="1919" height="1040" alt="cpp-scratch-py-1" src="https://github.com/user-attachments/assets/6a432a42-7886-4de2-a2f6-01165ae43ddd" />

## Install and run

Use Linux, Python 3.10 or later with curses, and at least one C++ driver and its toolchain on `PATH`. The application uses the Python standard library.

```sh
./install.sh
scpp
```

The installer copies the runtime to `~/.local/bin/scratch-cpp-py` and creates the `~/.local/bin/scpp` launcher. Add `~/.local/bin` to your shell's `PATH` if needed. Run `scpp` from any directory. Relative export paths resolve from the directory you launch it in.

You can run from the checkout with `python3 main.py`. To remove the installed app directory and launcher, run `./uninstall.sh` from the checkout.

To open an existing C++ file in the editable Source pane, or open it in read-only Mirror mode, run:

```sh
scpp path/to/example.cpp
scpp path/to/example.cpp --mirror
```

The path must name a readable UTF-8 `.cpp` file. Relative paths are resolved from the launch directory; quote paths containing spaces. An explicitly supplied file takes precedence over the saved Source buffer. Without `--mirror` it is an editable copy: use Export to save it. With `--mirror`, subsequent external saves are watched and run automatically. `--mirror` by itself is ignored.

The terminal needs at least 40 columns and 12 rows. Source and Assembly share the top row of panes, with their headers at terminal row 0. Output and Tools share the row below it. Both splits are 50/50. Source, Assembly, Output and Tools have numbered gutters. The bottom footer is split with Mirror on the left below Output and Markdown Export on the right below Tools, followed by a modal footer bar.

The compiler menu inventories `g++`, `clang++`, and versioned names such as `g++-12` and `clang++-19`. Clang is selected when available, with GCC as the fallback. Both start with `-O0` and `-g`. Each compiler family keeps its own options. Compiler listings and option checkboxes share one line in the default footer mode, separated by `|`.

The source buffer opens with the previous saved Source, or the runnable template from `config/template.cpp` when none exists, unless a file is supplied on the command line. **Reset** reloads the template, **Clear** empties the buffer, **Format** applies the built-in whitespace and brace indentation pass, and **Run** builds and runs the current source. The bottom footer defaults to compiler options and can show help or the application path.

Hold Shift while using the arrow keys to select source text, including selections spanning multiple lines. **Copy** and **Cut** operate on the selected text. **Paste** replaces an active selection or inserts at the caret. Cut and Paste can be undone.

Source highlighting uses a shared slightly dimmed content color for ordinary text across all body panes. Comments are dimmed, C++ keywords are bold yellow, built-in types are bold light blue, string literals are lime green, semicolons are bold white, and the matching closing bracket is bold white when the caret is on an opening bracket.

## Controls

| Action | Key |
| --- | --- |
| Move focus between panes | Alt+Arrow keys |
| Choose a control within a header | Left / Right |
| Activate a focused control | Enter / Space |
| Insert a literal tab in the editor | Tab |
| Show help / compiler options / application path footer | F1 / F2 / F3 |
| Select source text | Shift + Arrow keys |
| Resize the shared pane boundaries | Shift + Alt + Arrow or Shift + Ctrl + Arrow |
| Undo / redo | Ctrl+Z / Ctrl+Y or the source header buttons |
| Format source | **Format** in the Source header |
| Cut / copy / paste selected source text | Ctrl+Alt+X / Ctrl+Alt+C / Ctrl+Alt+V or the source header buttons; shared with the system clipboard when supported. Terminal-native bracketed paste inserts a complete block in the focused editable field, including Mirror and Export paths. |
| Build and run Source or focused Bit Calc | F5 |
| Scroll Assembly, Output, or Tools | Arrows, Page Up / Page Down, Home / End |
| Cycle Tools body and toolbar (Bit Calc: memory, expression, toolbar) | Tab |
| Insert the selected include | Enter / Space in the Includes list |
| Export Markdown or save the source as C++ | Focus Export, choose **Complete - md** or **Source - cpp**, then Enter |
| Connect or disconnect a mirrored C++ file | Enter in the Mirror path field, or the Connect/Disconnect buttons |
| Quit | F10 or Ctrl+C |

In terminals with mouse reporting, click controls or pane bodies and use the wheel to scroll the text pane under the pointer.

Alt+Left and Alt+Right move between panes in the same row. Alt+Down takes Source to Output or Assembly to Tools. Output leads to Mirror and Tools leads to Export. Move up from the source editor to reach its toolbar and footer compiler controls.

Shift+Alt+Up/Down or Shift+Ctrl+Up/Down moves the shared boundary between the upper and middle rows. Shift+Alt+Left/Right or Shift+Ctrl+Left/Right moves the shared center boundary across all three rows. The `<` and `>` buttons in the Assembly header resize the center boundary; the `^` and `v` buttons in the Tools header resize the horizontal boundary. Double-click `^` centers the upper and middle pane heights; double-click `v` gives the middle panes their minimum height. The footer panes cannot be resized vertically; each pane is clamped to a header plus one content line and a gutter plus eight content columns.

Enter a C++ path in the Mirror field and activate **Connect** to load it into Source and watch for saved changes. Each detected save updates Source and automatically runs it. While connected, Source is scrollable but read-only and only **Run** remains enabled. Activate **Disconnect** to clear the path and restore editing.

Tools opens in Includes mode, which lists common C++17 and POSIX headers from `config/includes.csv`. Choose a category to filter and choose it again to clear the filter. Click a header or press Enter on it to insert it into Source. Headers already in the source are hidden. Ctrl+Z undoes insertion from either Includes or Source.

**Bit Calc** is the other Tools mode. Click [Bcalc] in the Tools header. Nine 64-bit registers (a, b, c, d, e, f, g, h, r) display eight groups of eight bits and a `dec:` value. Click and edit the decimal value for a–h to update its bits live; r remains read-only. Enter accepts a valid value and Escape restores the prior value. Decimal input is limited to unsigned 64-bit values. Click a bit to toggle it in a–h; r is read-only in the UI but writable by C++ code. Each editable register has dimmed [X] clear, [<<]/[>>] one-bit shifts, [<<8]/[>>8] eight-bit shifts and [|0x7F] to set the lowest eight bits to ones. [Hist B] and [Hist F] browse the last eight complete register snapshots, including the initial zero state. Successful runs add a snapshot only when the complete register set changes; manual edits and [Reset] do not add history. Browsing back and running a changed result discards forward history. [Reset] zeros all nine without changing the expression. Ones are bright white; zeros are dim.

Enter C++17 statements below Code: (for example, `b = a; c = b; d = c; e = d; f = e; g = f; h = g; r = h;`). [Run] or F5 with Bit Calc focused compiles and runs the statements using the selected compiler and flags, then updates all nine registers together. Registers not referenced in the code start that run at zero, so stale values clear automatically. A trailing semicolon is added for execution when omitted; trailing spaces and line breaks do not prevent detection. There is no separate result pane. Errors appear below the code and preserve the memory values. The program must complete normally and emit the template's nine register lines without extra runtime output. Source, Assembly and Output are unaffected. The calculator uses the existing compilation and execution limits but skips assembly generation. Memory and code are retained while switching tools, not across restarts; editing and tool switching are locked while running.

Use [M] to maximize Tools for the full bit rows, or use arrows in memory focus for vertical/horizontal scrolling. Tab cycles memory, code and toolbar; the code supports normal text input, selection, clipboard and undo/redo. [Copy] after Code: copies the full code; [Copy All] copies all binary and decimal register values, a blank line, and the full code, without the UI controls. Source and Bit Calc use one shared clipboard. On POSIX, the app tries `xclip`, then `wl-copy`/`wl-paste`, then OSC 52 for copy. Paste reads from `xclip` or `wl-paste` when available and falls back to the in-app clipboard. Mouse wheel scrolls the body. The calculator can be used while Source is mirrored.

Dimmed text at the top or bottom of a pane indicates that more lines are available in that direction. The color palette, keyboard reference, and shared defaults are in `config/settings.py`.

## OS Support

- Linux ✅
- MacOS ⚠️ Likely - Untested
- Windows 🗒️ TODO

## Build and export

The scratchpad compiles with C++17, generates assembly with the same options, then runs the executable with EOF on stdin. It uses a two-second timeout per version probe, 15 seconds per compiler stage, and five seconds for execution. The run command is displayed with its original temporary paths, which are cleaned up after the run.

Enter or paste a directory or exact `.md`/`.cpp` path in the Export field. The Mirror field also accepts pasted external paths. Paths can contain spaces and may be absolute, relative to the launch directory, or start with `~/`. **Complete - md** creates `cpp-scratch_yyMMdd-hhmmss.md` in a directory (or writes the exact `.md` path); **Source - cpp** creates `cpp-scratch_yyMMdd-hhmmss.cpp` in a directory (or writes the exact `.cpp` path). Markdown contains the full command, current editor text, assembly, and output or errors; CPP contains only the Source buffer. Saving within the same second to the same directory preserves the earlier file.
