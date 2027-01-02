# Copilot instructions

## Project and development workflow

- This is a Linux terminal C++ scratchpad implemented in Python 3.10+ with curses and standard-library dependencies. Preserve the existing behavior and capability-based organization; avoid adding third-party dependencies without an explicit requirement.
- Before making any change to code, tests, configuration, tooling or documentation, locate and update the relevant specification first. Consult the root `SPEC.md` index, then the affected directory's `SPEC.<directory>.md`. For cross-capability changes update every affected spec before implementation.
- Every directory containing Python files must have a `SPEC.<directory>.md` file, using its exact snake_case directory name. Each spec starts with an `Overview` section and covers its directory's responsibilities. Keep the root `SPEC.md` to its two sections: the Overview for `main.py` and install/uninstall plus project-wide rules, followed by the index of scoped specs with one-line summaries. Update the index when capability directories or spec paths are added, removed, renamed or changed.
- Keep `README.md` in sync whenever a change affects behavior, usage, installation, controls or other information it currently documents. Preserve unrelated user changes.
- Use single-line commit messages of at most 64 characters, including spaces. Respect a user-specified message when it meets this limit.

## Python quality and architecture

- Write small, strictly single-responsibility functions with clear, descriptive names. Organize code by capability and split responsibilities into focused modules rather than large mixed-purpose functions.
- Begin each Python file with a module-level block docstring explaining its responsibility and important boundary. Keep `main.py` as the only Python module at the repository root.
- Aim to keep each source file, including tests and scripts, under 300 physical lines, counting imports, comments and blank lines. Exceed 300 only when genuinely necessary; 500 lines is an absolute maximum. Prefer splitting by responsibility, and explain any necessary exception.
- Keep shared configuration, display roles, colors, brightness, and shared defaults in `config/settings.py`; keep constants that are specific to one module close to their use.
- Keep new OS-specific logic inside an appropriate `*_kernel` folder and communicate through platform-neutral interfaces. Curses setup, input and rendering belong in `terminal_kernel/terminal_posix.py`; POSIX filesystem operations belong in `file_kernel/file_posix.py`.
- `compiler/process_posix.py` is an existing legacy exception for POSIX process operations. Keep it isolated behind its current interface; migrate its OS-specific implementation into an appropriate kernel when an in-scope refactor changes that boundary. Do not spread platform-specific code into other capabilities.
- Keep capability models and rendering data independent of curses. Use immutable compiler inventory and run results for communication between worker jobs and the main thread; update UI state and call the terminal only on the main thread.

## Terminal, data and installation invariants

- Prepare a complete platform-neutral terminal frame before presentation. Stage changed rows or spans as needed and perform at most one curses screen commit per presented frame. Avoid full physical redraws during ordinary typing; retain flicker-free resize and cursor behavior.
- Preserve underlying source, assembly and output data when clipping, scrolling, highlighting or applying overflow dimming. Export full stored content rather than only visible rows.
- Keep compiler discovery and execution responsive using background work, bounded output, timeouts and proper process cleanup. Publish each completed run as one coherent result.
- Install the runtime and config data under `~/.local/bin/scratch-cpp-py` and the executable `scpp` launcher under `~/.local/bin`, without requiring sudo. Preserve the two installation-local state files on upgrades, and do not overwrite unmanaged installations or launchers. Keep install/uninstall scripts executable in Git.
- Keep export publication atomic and non-overwriting. Preserve the existing mirror, persistence and command-line startup contracts documented in their scoped specs.

## Verification

- Add or adjust focused tests for behavior changes and edge cases. Run `python -m unittest discover -s tests -q` from the repository root, and run relevant installer or compiler checks when those boundaries change. Report any unavailable tools or unrun checks.
- Check that every Python-containing directory has its correctly named spec, every root-index link resolves, the root spec still has two sections, and any changed files respect the line limits.
