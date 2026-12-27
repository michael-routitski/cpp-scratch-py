"""Start the Linux C++ scratchpad with its POSIX backend implementations."""

from application.app import Application
from compiler.process_posix import PosixProcesses
from file_kernel.file_posix import PosixFiles
from terminal_kernel.terminal_posix import open_terminal


def main() -> None:
    with open_terminal() as terminal:
        Application(terminal, PosixFiles(), PosixProcesses()).run()


if __name__ == "__main__":
    main()
