# Result display specification

## Overview

`result_display` derives a fixed command header, fixed execution-status strip, independently scrollable output rows and source error locations from the latest immutable run result.

## Header, status and output

Start the fixed header with `Output`, then two spaces and the exact POSIX-shell-quoted primary build command if a build was attempted. Clip without wrapping; retain the full command for export. Below it, draw the status across the full content width starting after the numbered gutter, with bold white text. A successful execution shows `SUCCESS` on subdued green; a nonzero execution exit shows `ERROR (code <code>)` on red; a failed build, assembly, source write or other pre-execution stage shows `BUILD FAILED` on red. If all build stages succeed with case-insensitive `warning` in compiler output, show `BUILD WARNINGS` on subdued orange/yellow. Before any result, leave the strip blank. Preserve the focused/unfocused gutter background.

The remaining body is read-only, line-numbered and independently scrollable vertically and horizontally without wrapping. Preserve blank lines, indentation and diagnostic text. Replace invalid UTF-8 and safely represent control characters while retaining line feeds and tabs. Reset offsets on new results and render an empty body for successful empty output. Keep full stored text independent of clipping and scrolling for export; apply shared overflow and gutter tones.

## Error locations and files

`errors.py` recognizes `main.cpp:<line>:<column>` in failed output and converts one-based positions into zero-based source locations for the editor's red suffix highlight. Do not apply a diagnostic to source that differs from the result snapshot. `buffer.py` owns the command, status classification, result text and viewport data.
