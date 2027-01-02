# Source editor specification

## Overview

`code_editor` owns the C++ source buffer, caret, undo/redo, linear selection, formatting, include insertion, source highlighting and display-ready source rows. The application owns shared clipboard state and OS coordination. Terminal operations and physical layout belong to other capabilities.

## Editing and controls

The Source header provides `[Run] [Reset] [Clear] [Copy] [Cut] [Paste] [Undo] [Redo] [Format]`. Run is green, Reset yellow and Clear red while the pane is active; all use the inactive style otherwise. Run/F5 delegates to application compilation and is disabled during discovery or a run. Reset restores the exact template from [config](../config/SPEC.config.md); Clear empties the source. Both reset the caret and record an undoable change. The initial source has no history entry. Each edit records both text and caret, and a fresh edit clears redo. Run, scrolling, resizing and export do not create edits.

Maintain a linear selection with anchor and active caret. Shift+Left/Right extends by character; Shift+Up/Down extends to the corresponding adjacent-line column, selecting intervening lines in full and allowing partial endpoints. Do not implement rectangular, word, double-click or mouse-drag selection. A non-Shift navigation key collapses a selection to the appropriate endpoint before moving. Typing, Tab, Enter, Backspace and Delete replace/remove a selection as one edit. Tab inserts a literal tab.

Copy/Cut operate only on a nonempty selection and share actions with Ctrl+Alt+C/X. Copy and Cut return selected text to the application clipboard service. Copy has no undo record; Cut removes the range, moves the caret to its start and is one undoable edit. Paste/Ctrl+Alt+V obtains text from the shared clipboard service; it replaces a selection or inserts at the caret, clears the selection and positions the caret after inserted text. Enable Paste when internal clipboard text exists or a system clipboard reader was detected at startup. It is one undoable edit. Mirror mode disables editing and all source controls except Run, while retaining scrolling.

## Formatting and includes

Format applies one undoable transformation to the whole editable buffer. Collapse repeated blank lines to one, preserve leading indentation, and collapse interior runs of spaces to one except spaces immediately before `=`. Preserve spaces in string, character and line-comment text. Use a brace-depth pass: statements inside `{` are four spaces deeper than the opening line, closing braces align with their opener, and braces in strings or comments do not change depth. Formatting does not invoke a compiler and leaves already formatted input unchanged.

Recognize actual `#include` directives, including quoted names, and ignore apparent directives inside comments and strings. Insert a chosen header after the last include, outside an enclosing conditional when necessary; insert at the beginning if none exist. Preserve the caret's logical position, avoid duplicates and record insertion as one ordinary undoable edit. Undo makes the header available again in [Includes](../tools_display/SPEC.tools_display.md).

## Highlighting and viewport

Preserve source text and use shared `CONTENT` for ordinary text. Preprocessor directives are magenta, parentheses teal and braces yellow. `namespace`, `class`, `struct` and `enum` are bold yellow; `//` and the remainder of its line use the disabled-control foreground. Built-in types, including fixed-width signed and unsigned integer types, are bold desaturated light blue; double-quoted strings are desaturated lime; semicolons are bold full white. When the caret is on an opening `(`, `[` or `{`, highlight the matching closing bracket bold full white, ignoring strings and comments while matching.

On a failed build of the unchanged source, use the parsed `main.cpp:<line>:<column>` location to apply a red background from the one-based character position to the end of that source line; leave the gutter and preceding text unchanged. Discard stale error highlighting after source changes. Source rows retain independent vertical and horizontal scrolling; wheel scrolling may hide the cursor and keyboard movement/editing resumes tracking it. Apply the shared overflow behavior from [application](../application/SPEC.application.md).

## Files

- `buffer.py`: source lines, text ranges, caret and position operations.
- `history.py`: undo/redo edits and caret restoration.
- `editing.py`: editing actions, selection and include insertion.
- `formatter.py`: dependency-free whitespace and brace indentation pass.
- `includes.py`: recognize source directives and calculate insertion locations.
- `highlight.py`: tokenize source and locate matching brackets and diagnostic ranges.
- `view.py`: source controls, styled visible rows, selection and caret.

The Bit Calc expression uses an independent Editor and the shared syntax/selection rendering and caret placement helpers, without Source persistence, mirror or include insertion.

The editor also accepts one `paste_text` key event from the terminal for bracketed terminal-native paste. Insert the entire payload, including all line breaks, as one undoable edit and clear any active selection.
