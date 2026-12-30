"""Parse startup arguments and load or mirror an explicitly supplied C++ file."""

import argparse
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class StartupOptions:
    source_path: Path | None = None
    source_text: str | None = None
    mirror: bool = False


class StartupError(Exception):
    """Report a startup failure after the terminal has been restored."""


def parse_startup(argv, files) -> StartupOptions:
    parser = argparse.ArgumentParser(description="Interactive C++ scratchpad")
    parser.add_argument("cpp_file", nargs="?", help="C++ source file to open (.cpp)")
    parser.add_argument("--mirror", action="store_true", help="watch the source file for changes")
    args = parser.parse_args(argv)
    if args.cpp_file is None:
        return StartupOptions()
    if Path(args.cpp_file).suffix != ".cpp":
        parser.error("source file must have a .cpp extension")
    try:
        path = files.resolve_file(args.cpp_file, files.current_directory())
        source = files.read_text(path)
    except (OSError, RuntimeError, UnicodeError, ValueError) as error:
        parser.error(f"cannot open source file: {error}")
    return StartupOptions(path, source, args.mirror)


def apply_startup(app, options: StartupOptions, files) -> None:
    """Apply explicit input after restoring saved state; mirror uses its normal connect path."""
    if options.source_path is None:
        return
    if not options.mirror:
        app.editor.replace_external(options.source_text)
        return
    app.mirror.path = str(options.source_path)
    app.mirror.column = len(app.mirror.path)
    if not app.mirror.connect(files, app.cwd, app.editor):
        raise StartupError(f"cannot connect mirror: {app.mirror.feedback}")
