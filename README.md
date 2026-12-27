# cpp-scratch-py

A terminal scratchpad for compiling and running small C++ programs, inspecting their assembly, and saving experiments as Markdown.

## Install and run

Use Linux, Python 3.10 or later with curses, and at least one C++ driver and its toolchain on `PATH`. The application uses the Python standard library.

```sh
./install.sh
scpp
```

The installer copies the runtime to `~/.local/bin/scratch-cpp-py` and creates the `~/.local/bin/scpp` launcher. Add `~/.local/bin` to your shell's `PATH` if needed. Run `scpp` from any directory. Relative export paths resolve from the directory you launch it in.

You can run from the checkout with `python3 main.py`. To remove the installed app directory and launcher, run `./uninstall.sh` from the checkout.

The terminal needs at least 40 columns and 12 rows. The source and assembly panes resize in a 60/40 split after reserving the divider column.

The compiler menu inventories `g++`, `clang++`, and versioned names such as `g++-12` and `clang++-19`. Clang is selected when available, with GCC as the fallback. Both start with `-O0` and `-g`. Each compiler family keeps its own options.

The source buffer opens with a runnable C++ template. **Reset** restores the template, **Clear** empties the buffer, and **Run** builds and runs the current source. The bottom status bar lists the keyboard shortcuts.

## Controls

| Action | Key |
| --- | --- |
| Move between the editor, panes and controls | Tab / Shift+Tab |
| Choose a control within a header | Left / Right |
| Activate a focused control | Enter / Space |
| Insert indentation in the editor | F2 |
| Undo / redo | Ctrl+Z / Ctrl+Y or the source header buttons |
| Build and run | F5 |
| Scroll assembly or output | Arrows, Page Up / Page Down, Home / End |
| Save from the export directory field | Enter |
| Quit | F10 or Ctrl+C |

You can also click controls and pane bodies in terminals with mouse reporting.

## Build and export

The scratchpad compiles with C++17, generates assembly with the same options, then runs the executable with EOF on stdin. It uses a two-second timeout per version probe, 15 seconds per compiler stage, and five seconds for execution. The run command is displayed with its original temporary paths, which are cleaned up after the run.

Enter an existing directory in the footer and activate **Save**. Paths can contain spaces and may be absolute, relative to the launch directory, or start with `~/`. Each `cpp-scratch_yyMMdd-hhmmss.md` contains the full command, current editor text, assembly, and output or errors. Saving within the same second to the same directory preserves the earlier file.
