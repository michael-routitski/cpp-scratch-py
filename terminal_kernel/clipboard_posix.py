"""Discover POSIX clipboard tools once, then read and publish clipboard text."""

import base64
import shutil
import subprocess
import sys


class PosixClipboard:
    def __init__(self):
        self.xclip = shutil.which("xclip")
        self.wl_copy = shutil.which("wl-copy")
        self.wl_paste = shutil.which("wl-paste")

    @property
    def can_paste(self) -> bool:
        return self.xclip is not None or self.wl_paste is not None

    def copy(self, text: str) -> None:
        payload = text.encode("utf-8")
        candidates = (
            (self.xclip, ("-selection", "clipboard")),
            (self.wl_copy, ()),
        )
        for executable, arguments in candidates:
            if executable and run_clipboard_command((executable, *arguments), payload):
                return
        copy_with_osc52(payload)

    def paste(self) -> str | None:
        readers = (
            (self.xclip, ("-selection", "clipboard", "-out")),
            (self.wl_paste, ()),
        )
        for executable, arguments in readers:
            if executable:
                text = read_clipboard_command((executable, *arguments))
                if text is not None:
                    return text
        return None


def run_clipboard_command(command: tuple[str, ...], payload: bytes) -> bool:
    try:
        subprocess.run(
            command, input=payload, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            check=True, timeout=2,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return True


def read_clipboard_command(command: tuple[str, ...]) -> str | None:
    try:
        result = subprocess.run(
            command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            check=True, timeout=2,
        )
        return result.stdout.decode("utf-8")
    except (OSError, UnicodeError, subprocess.SubprocessError):
        return None


def copy_with_osc52(payload: bytes) -> None:
    encoded = base64.b64encode(payload).decode("ascii")
    try:
        sys.stdout.write(f"\x1b]52;c;{encoded}\x07")
        sys.stdout.flush()
    except OSError:
        pass
