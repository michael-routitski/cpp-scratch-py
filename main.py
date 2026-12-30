"""Start the Linux C++ scratchpad with its POSIX backend implementations."""

import sys

from application.app import Application
from application.startup import StartupError, apply_startup, parse_startup
from compiler.process_posix import PosixProcesses
from file_kernel.file_posix import PosixFiles
from terminal_kernel.terminal_posix import open_terminal


def main(argv=None) -> int:
    files = PosixFiles()
    options = parse_startup(argv, files)
    try:
        with open_terminal() as terminal:
            app = Application(terminal, files, PosixProcesses())
            apply_startup(app, options, files)
            app.run()
    except StartupError as error:
        print(f"scpp: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
