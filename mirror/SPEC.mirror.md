# Mirror specification

## Overview

`mirror` manages a C++ file path, connection controls and polling state so an external editor can drive the read-only Source pane.

## Connection and presentation

The bottom-left pane displays `Mirror`, `[Connect]`, `[Disconnect]`, and a path field with the fixed ` > ` gutter. Accept typed text, bracketed terminal paste and the shared clipboard paste shortcut at the caret, including paths copied externally. Connect is enabled only for a nonempty path while disconnected; Disconnect is enabled only while connected. A failed connection retains the entered path and shows concise feedback in the header.

On Connect resolve the path relative to startup working directory, expand `~`, require an existing regular file, read UTF-8 through the file kernel and replace Source without an undo entry. Retain the resolved path and identity stamp; show `Mirror Enabled` in bold yellow in the active header. Source remains scrollable and Run remains enabled, but source edits, Reset, Clear, Copy, Cut, Paste, Undo, Redo and Includes insertion are disabled. A command-line `.cpp --mirror` uses this same connection path.

## Watch and disconnect

`view.py` polls through the filesystem backend between event-loop iterations, detecting saved changes from identity, modification timestamp and size. Read changed content, update Source without an undo entry, and request the same Run action as the Source button. If discovery or a run is busy, application retains one pending rerun for the newest content. An unreadable file preserves connection, shows the OS error and retries on the next poll without starting a run. Disconnect clears path and file state and restores normal Source editing. File reading/stamping belongs to [file_kernel](../file_kernel/SPEC.file_kernel.md); job scheduling belongs to [application](../application/SPEC.application.md).
