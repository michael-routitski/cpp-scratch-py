# Persistence specification

## Overview

`persistence` saves Source and shared pane-boundary positions in two fixed installation-local files and restores them independently of the launch directory.

## Source and layout

Resolve the installation directory from the application package and use the file kernel to read and overwrite `.cpp-scratch-source.cpp` and `.cpp-scratch-layout.txt`. Never create timestamped state files or intercept quit keys. On startup restore readable UTF-8 source without an undo entry; fall back to the template if absent or invalid. An explicit command-line `.cpp` overrides the restored source. At the beginning of every Source Run action overwrite the complete Source state, including when a run is rejected because discovery or another run is active.

After every accepted pane resize overwrite the layout file with exactly two LF-terminated entries: `H_PCT=<value>` and `V_PCT=<value>`. `H_PCT` is upper-pair height divided by the resizable vertical area; `V_PCT` is left-column width divided by terminal width. Validate both as finite values strictly between 0 and 1, recompute positions on startup and clamp them to current pane minima. Preserve proportions across terminal sizes. Maximization must not write or modify persisted boundaries. The installer preserves these files across upgrades.

`state.py` owns filenames, percentage data, parsing, validation and filesystem boundary calls; `__init__.py` defines the package.

Bit Calc memory, expression and tool selection are session-only; do not add persistence files or save Source on calculator runs.
