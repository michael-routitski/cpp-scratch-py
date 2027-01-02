# Assembly display specification

## Overview

`asm_display` owns the read-only assembly viewport, instruction-comment post-processing and AT&T syntax coloring. It produces display-ready spans without changing compiler files or depending on curses.

## Assembly and instruction descriptions

Show the last completed run's full assembly, independently scrollable vertically and horizontally, with a fixed one-line header. Replace the assembly, including clearing it on a result without assembly, and reset scroll offsets when a new result arrives. Keep the prior result while a new run executes; show `Running...` in the header when space allows.

At startup load the installed `config/assembly_comments.csv` once. Its UTF-8 columns are `instruction,comment`; keys are unique lowercase x86 AT&T mnemonics and descriptions are 32–64 characters. Match a complete first mnemonic after optional indentation. Append its explanation after an aligned `#` comment; if an existing compiler comment is present, retain it and append ` | ` and the explanation. Do not treat a hash inside a quoted string as a comment. Leave directives beginning `.`, labels, comments, blank lines and unknown instructions unchanged. An absent/invalid catalog disables annotation without blocking startup. Annotate the published run result once so the Assembly pane and Markdown export contain the same lines even after a runtime failure. Do not modify the generated assembly file.

## Syntax styles

Instruction mnemonics use the bold desaturated light blue of source built-in types. Inventory functions from `.type <symbol>,@function` or `%function` before displaying any row; this identifies static functions and declarations preceding `.type`. Highlight each function name only at its first declaration or definition in the complete buffer, whether `.type`, `.globl`, `.global`, `.weak`, `.local` or a label. Scrolling must not highlight it again. Treat `main` as a function when its definition is present even without `.type`. Object declarations are not functions. `.cfi_startproc`, `.cfi_endproc`, Clang `.Lfunc_endN:` and GCC `.LFEN:` use brace yellow independently of function-name highlighting. Registers starting `%` are magenta; immediates starting `$` are teal; `#` comments are dim. Preserve quoted text and original instructions. Apply shared scroll and overflow tone rules without replacing syntax styles.

## Files

- `buffer.py`: viewport, catalog lifetime and first-function occurrence inventory.
- `postprocess.py`: validate the catalog and add comments to known instruction lines.
- `highlight.py`: identify semantic spans and function boundary cues.
