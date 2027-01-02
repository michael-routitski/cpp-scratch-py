# Export specification

## Overview

`export` owns the bottom-right Export path field, snapshot formatting and publication of either the complete scratchpad as Markdown or the current Source buffer as C++.

## Controls and destination

Show `Export [Complete - md] [Source - cpp]` and an editable path with the fixed ` > ` gutter, using the pane's active/inactive appearance. Accept typed text, bracketed terminal paste and the shared clipboard paste shortcut at the caret, including paths copied externally. Accept spaces and expand a leading `~`; resolve relative paths from the startup working directory. Classify the trimmed input ending in `.md` or `.cpp` as the exact destination; otherwise require an existing directory and generate `cpp-scratch_{yyMMdd-hhmmss}.md` or `.cpp` with local 24-hour time. An exact filename is used as supplied. Report blank input, missing parent, invalid paths, collisions and write failures in the header; preserve the field and focus. Show `Saved <filename>` on success, with feedback dismissed by the next keypress.

## Snapshot and format

Complete - md takes a coherent snapshot of the complete current Source and most recently published command, annotated assembly and output, independent of scrolling, clipping or a new run in progress. It never starts a build. If Source differs from the displayed run snapshot, add `Source has changed since the displayed run.` Before the first run add `No run has completed.` and use empty command, assembly and output fences. Source - cpp writes only the current complete source as UTF-8 C++ text.

Write UTF-8/LF Markdown titled `# C++ scratchpad`, followed by sections in this exact order: `## Compiler command` with `sh` fence, `## Source` with `cpp` fence, `## Assembly` with `asm` fence, and `## Output` with `text` fence; use `## Error` on failure. Preserve indentation and blank lines. Each backtick fence is at least three characters and longer than any backtick run in its block; add a newline before a closing fence when needed. UI styling and viewport state are not exported.

Publish complete data atomically without overwriting an existing destination, through the file kernel. A same-second collision preserves the first artifact and reports feedback; failures leave no partial final file. `view.py` owns path editing and feedback, `markdown.py` owns serialization independently of filesystem operations, and `save.py` resolves and publishes snapshots/source.
