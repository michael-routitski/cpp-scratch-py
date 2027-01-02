"""Publish copied text through available POSIX clipboard mechanisms."""

import base64
import shutil
import subprocess
import sys


def copy_to_system_clipboard(text: str) -> None:
    """Try X11, Wayland, then the terminal clipboard escape protocol."""
    payload = text.encode("utf-8")
    for command, arguments in (
        ("xclip", ("-selection", "clipboard")),
        ("wl-copy", ()),
    ):
        if shutil.which(command) and run_clipboard_command((command, *arguments), payload):
            return
    copy_with_osc52(payload)


def run_clipboard_command(command: tuple[str, ...], payload: bytes) -> bool:
    try:
        subprocess.run(
            command, input=payload, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            check=True, timeout=2,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return True


def copy_with_osc52(payload: bytes) -> None:
    encoded = base64.b64encode(payload).decode("ascii")
    try:
        sys.stdout.write(f"\x1b]52;c;{encoded}\x07")
        sys.stdout.flush()
    except OSError:
        pass
