# Test specification

## Overview

`tests` verifies capability contracts and their integration without requiring an interactive terminal. Run the standard-library suite from the repository root with `python -m unittest discover -s tests -q`; use real compilers when available and skip unavailable optional drivers.

## Test ownership

| File | Coverage |
| --- | --- |
| `test_startup_arguments.py` | Explicit `.cpp`, persisted-source precedence, `--mirror`, validation before curses and connection failure. |
| `test_ui.py` | Editor behavior, responsive layout, headers, modal footer, keyboard/mouse input and incremental single-commit frames. |
| `test_navigation_overflow.py`, `test_overflow_dimming.py` | Spatial focus, hidden-edge tones, retained syntax styles and gutter levels. |
| `test_resize.py`, `test_maximize.py` | Shared dividers, minimum sizes, buttons and double-clicks, transient maximize and restoration. |
| `test_formatter.py`, `test_selection.py`, `test_source_highlight.py` | Whitespace formatting, linear selection and clipboard, source colors and matching brackets. |
| `test_includes_reference.py` | Includes catalog, filtering, insertion/undo, focus-before-insert and assembly token display. |
| `test_assembly_comments.py`, `test_assembly_colors.py` | Catalog-driven instruction annotations, compiler comments, function inventory and first-occurrence colors. |
| `test_compiler_export.py` | Discovery and options, process timeouts, build/run results, output statuses, destination and export behavior. |
| `test_mirror.py`, `test_persistence.py` | Mirror connection/watch/autorun/read-only behavior and source/layout restoration and save. |

## Cross-capability acceptance

- Discovery handles GCC/Clang aliases, missing drivers, unknown versions and probe timeouts; Clang is preferred and `-O0 -g` start selected. Flag changes are isolated per family, and the recorded command matches the actual primary argv.
- Source controls and shortcuts perform undoable edits, formatting, selection, cut/copy/paste through the shared clipboard service, and includes insertion; Bit Calc copy buttons and expression shortcuts use the same service. Syntax styles, bracket matching and current-only compiler error highlighting survive clipping and scrolling.
- All four main panes have consistent active/inactive headers and gutters. Source/Assembly start at row 0; Mirror/Export remain below Output/Tools. The Tools title, mode buttons, separator and mode actions share one header line. Resize controls move shared boundaries with minima; maximize hides other panes and restores unchanged sizing. Overflow preserves syntax colors and applies the two body/gutter tones.
- Compiler output, assembly and status are published coherently. Successful, warning, build failure and runtime failure strips have correct labels; output/assembly scroll independently. Annotated instructions retain prior comments and exports contain the same annotated assembly. Function symbols are highlighted only at their first full-buffer declaration/definition.
- Opening a `.cpp` overrides persisted source; plain input is an editable copy, mirror input is watched and read-only, and invalid input exits before curses. External saves queue a normal rerun; disconnected source is editable. No file with `--mirror` retains normal startup.
- Source state is overwritten on Run and layout percentages on resize; invalid state falls back safely and different terminal sizes clamp restored layout. Installation preserves state on upgrade and creates an executable wrapper forwarding arguments.
- Markdown and C++ export support directories, exact paths, spaces and relative paths. Markdown contains the full command/source/assembly/output snapshot and dynamically safe fences; failed writes and collisions do not replace an earlier file. No run produces explanatory empty sections.
- A complete frame is staged before presentation, unchanged frames are skipped, ordinary edits avoid screen-clearing, and each presented frame uses at most one physical commit. Terminal state is restored on exit and startup failure.

- `test_bitcalc.py`: nine-register bit order/editing, aligned editable decimal fields and uint64 bounds, strict protocol and register ordering, unreferenced-register clearing and trimmed semicolon insertion, actual C++ execution, error preservation, tool switching, clipping and hit regions, expression editing and busy isolation.
- `test_bitcalc_decimal.py`: live decimal-to-bit updates, maximum uint64, overflow rejection, Escape restoration, clicked-field keyboard focus, zero/one decimal color mapping, and invalid-value run blocking.
- `test_bitcalc_clipboard.py`: expression-only and full-pane clipboard output, including the grouped binary and decimal values without UI controls.
- Bit Calc view tests cover the `Code:` header background, dim copy controls, and a gutter that numbers code lines from 1 while leaving memory and the header unnumbered.
- `test_terminal_clipboard.py`: one-time clipboard backend discovery, cached xclip/Wayland priority, external reads, OSC 52 copy fallback, and failure tolerance.
- `test_application_clipboard.py`: shared internal/system clipboard behavior across Source, Bit Calc, Mirror and Export paths.
- `test_bitcalc_history.py`: run-only snapshot creation, eight-state cap, branch truncation, and Back/Forw button behavior.

- `test_terminal_input.py` and `test_selection.py`: bracketed multiline paste arrives as one complete event and becomes one undoable editor insertion.
- Mirror and Export path tests cover external clipboard paste and complete bracketed paste insertion at the caret.
