# C++ scratchpad specifications

## Overview

The project is a Linux terminal C++ scratchpad implemented in Python 3.10+ with the standard library and curses. `main.py` is the sole Python module at the repository root: it parses and validates startup input through `application/startup.py` before opening curses, wires the POSIX terminal, filesystem and process backends into `Application`, applies startup input, runs the application, and restores the terminal before reporting startup errors. It returns a nonzero exit status on invalid input or failed mirror startup. See the application specification for the detailed command-line contract.

`install.sh` installs the Python runtime packages, `main.py`, `config/template.cpp`, `config/bitcalc_template.cpp`, `config/includes.csv` and `config/assembly_comments.csv` to `~/.local/bin/scratch-cpp-py`, and creates the executable `~/.local/bin/scpp` wrapper that forwards every argument to Python. Installation requires no sudo. Stage the replacement under the same bin directory, guard against replacing unmarked installations or unmanaged launchers, and restore the old installation on failed publication. Preserve `.cpp-scratch-layout.txt` and `.cpp-scratch-source.cpp` across upgrades. `uninstall.sh` removes the managed installation and launcher only after checking their markers; it also removes the installation-local state files. Both scripts remain executable in Git.

Use single-responsibility, clearly named functions and start every Python file with a module-level responsibility docstring. Keep source files, including tests, under 300 physical lines when practical; exceed that only when genuinely necessary and never exceed 500 lines. Keep shared UI constants in `config` and OS-specific logic in the appropriate `*_kernel` boundary, including curses in `terminal_kernel/terminal_posix.py` and POSIX filesystem operations in `file_kernel/file_posix.py`. The existing `compiler/process_posix.py` is a legacy exception; isolate it behind its current interface and migrate it to an appropriate kernel as part of an in-scope refactor. All capability-specific requirements are in the following index.

`.github/copilot-instructions.md` records the project-wide development standards and workflow. Before any change, locate and update the relevant scoped specification first. Keep this index synchronized with Python-containing capability directories and their `SPEC.<directory>.md` files, and keep `README.md` current whenever its documented behavior changes. Use single-line commit messages of at most 64 characters.

## Index of capability specifications

- [application/SPEC.application.md](application/SPEC.application.md) — application startup, event routing, layout, focus, composition and shared viewport behavior.
- [asm_display/SPEC.asm_display.md](asm_display/SPEC.asm_display.md) — assembly viewport, instruction explanations and syntax highlighting.
- [code_editor/SPEC.code_editor.md](code_editor/SPEC.code_editor.md) — source editing, selection, history, formatting and highlighting.
- [compiler/SPEC.compiler.md](compiler/SPEC.compiler.md) — compiler discovery, options, build, assembly generation and execution.
- [config/SPEC.config.md](config/SPEC.config.md) — shared settings, theme and installed configuration data.
- [export/SPEC.export.md](export/SPEC.export.md) — Export path entry, Markdown snapshots and C++ source publication.
- [file_kernel/SPEC.file_kernel.md](file_kernel/SPEC.file_kernel.md) — platform-specific filesystem services and safe publication.
- [tools_display/SPEC.tools_display.md](tools_display/SPEC.tools_display.md) — tool selection, Includes catalog and Bit Calc working memory.
- [mirror/SPEC.mirror.md](mirror/SPEC.mirror.md) — external-file connection, watch state and mirror controls.
- [options_display/SPEC.options_display.md](options_display/SPEC.options_display.md) — compiler and option controls in the modal footer.
- [persistence/SPEC.persistence.md](persistence/SPEC.persistence.md) — installation-local source and proportional layout persistence.
- [result_display/SPEC.result_display.md](result_display/SPEC.result_display.md) — command, output status, diagnostics and source error locations.
- [terminal_kernel/SPEC.terminal_kernel.md](terminal_kernel/SPEC.terminal_kernel.md) — platform-neutral frames and POSIX terminal input, color and rendering.
- [tests/SPEC.tests.md](tests/SPEC.tests.md) — test coverage, cross-capability acceptance checks and verification.
