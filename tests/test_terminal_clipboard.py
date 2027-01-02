"""Verify POSIX system clipboard selection and OSC 52 fallback."""

import base64
import io
import subprocess
import unittest
from unittest.mock import patch

from terminal_kernel.clipboard_posix import copy_to_system_clipboard


class ClipboardTests(unittest.TestCase):
    @patch("terminal_kernel.clipboard_posix.subprocess.run")
    @patch("terminal_kernel.clipboard_posix.shutil.which")
    def test_prefers_xclip_when_available(self, which, run):
        which.side_effect = lambda command: "/usr/bin/xclip" if command == "xclip" else None

        copy_to_system_clipboard("a = b;")

        which.assert_called_once_with("xclip")
        self.assertEqual(run.call_args.args[0], ("xclip", "-selection", "clipboard"))
        self.assertEqual(run.call_args.kwargs["input"], b"a = b;")

    @patch("terminal_kernel.clipboard_posix.subprocess.run")
    @patch("terminal_kernel.clipboard_posix.shutil.which")
    def test_uses_wl_copy_when_xclip_is_missing(self, which, run):
        which.side_effect = lambda command: "/usr/bin/wl-copy" if command == "wl-copy" else None

        copy_to_system_clipboard("r = a;")

        self.assertEqual(which.call_args_list[0].args, ("xclip",))
        self.assertEqual(which.call_args_list[1].args, ("wl-copy",))
        self.assertEqual(run.call_args.args[0], ("wl-copy",))

    @patch("terminal_kernel.clipboard_posix.sys.stdout", new_callable=io.StringIO)
    @patch("terminal_kernel.clipboard_posix.shutil.which", return_value=None)
    def test_uses_osc52_when_clipboard_commands_are_missing(self, which, stdout):
        copy_to_system_clipboard("a = b;")

        encoded = base64.b64encode(b"a = b;").decode("ascii")
        self.assertEqual(stdout.getvalue(), f"\x1b]52;c;{encoded}\x07")

    @patch("terminal_kernel.clipboard_posix.sys.stdout", new_callable=io.StringIO)
    @patch("terminal_kernel.clipboard_posix.subprocess.run", side_effect=subprocess.CalledProcessError(1, "xclip"))
    @patch("terminal_kernel.clipboard_posix.shutil.which", return_value="/usr/bin/xclip")
    def test_falls_back_to_osc52_when_installed_command_fails(self, which, run, stdout):
        copy_to_system_clipboard("a = b;")

        self.assertEqual(run.call_count, 2)
        self.assertEqual(run.call_args_list[0].args[0][0], "xclip")
        self.assertEqual(run.call_args_list[1].args[0][0], "wl-copy")
        self.assertTrue(stdout.getvalue().startswith("\x1b]52;c;"))


if __name__ == "__main__":
    unittest.main()
