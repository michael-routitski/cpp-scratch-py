"""Launch and reap POSIX process groups with bounded, ordered output capture."""

import os
import selectors
import shlex
import signal
import subprocess
from dataclasses import dataclass
from pathlib import Path
from threading import Event
from time import monotonic


@dataclass(frozen=True)
class ProcessResult:
    output: bytes = b""
    error: str = ""
    truncated: bool = False
    returncode: int | None = None


class PosixProcesses:
    def quote(self, argv: tuple[str, ...]) -> str:
        return shlex.join(argv)

    def execute(
        self, argv: tuple[str, ...], cwd: Path, timeout: float,
        limit: int, cancel: Event,
    ) -> ProcessResult:
        if cancel.is_set():
            return ProcessResult(error="cancelled")
        try:
            process = subprocess.Popen(
                argv, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, start_new_session=True,
            )
        except (OSError, ValueError) as error:
            return ProcessResult(error=str(error))
        with process:
            try:
                return capture_output(process, monotonic() + timeout, timeout, limit, cancel)
            except OSError as error:
                return ProcessResult(error=str(error))
            finally:
                kill_group(process.pid)
                process.wait()


def kill_group(pid: int) -> None:
    try:
        os.killpg(pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def capture_output(process, deadline: float, timeout: float, limit: int, cancel: Event):
    output = bytearray()
    truncated = False
    with selectors.DefaultSelector() as selector:
        fd = process.stdout.fileno()
        selector.register(fd, selectors.EVENT_READ)
        while True:
            if cancel.is_set():
                return ProcessResult(bytes(output), "cancelled", truncated, process.poll())
            remaining = deadline - monotonic()
            if remaining <= 0:
                return ProcessResult(bytes(output), f"timed out after {timeout:g}s", truncated, process.poll())
            wait = min(remaining, 0.05)
            if not selector.get_map():
                code = process.poll()
                if code is not None:
                    return ProcessResult(bytes(output), exit_error(code), truncated, code)
                cancel.wait(wait)
                continue
            if selector.select(wait):
                chunk = os.read(fd, 65536)
                if not chunk:
                    selector.unregister(fd)
                    continue
                available = limit - len(output)
                output.extend(chunk[:available])
                truncated |= len(chunk) > available


def exit_error(code: int) -> str:
    if code < 0:
        return f"terminated by signal {-code}"
    return f"exited with status {code}" if code else ""
