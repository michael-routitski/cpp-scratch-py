"""Verify cached POSIX clipboard discovery, reads, writes, and fallback."""

import base64
import io
import subprocess
import unittest
from unittest.mock import patch

from terminal_kernel.clipboard_posix import PosixClipboard


class PosixClipboardTests(unittest.TestCase):
    @patch("terminal_kernel.clipboard_posix.subprocess.run")
    @patch("terminal_kernel.clipboard_posix.shutil.which")
    def test_xclip_is_cached_and_handles_copy_and_paste(self, which, run):
        which.side_effect = lambda command: "/bin/xclip" if command == "xclip" else None
        run.side_effect = [None, subprocess.CompletedProcess([], 0, stdout=b"external")]

        clipboard = PosixClipboard()
        clipboard.copy("local")
        self.assertEqual(clipboard.paste(), "external")

        self.assertEqual(which.call_count, 3)
        self.assertEqual(run.call_args_list[0].args[0], ("/bin/xclip", "-selection", "clipboard"))
        self.assertEqual(run.call_args_list[1].args[0], ("/bin/xclip", "-selection", "clipboard", "-out"))

    @patch("terminal_kernel.clipboard_posix.subprocess.run")
    @patch("terminal_kernel.clipboard_posix.shutil.which")
    def test_wayland_copy_and_paste_use_cached_pair(self, which, run):
        programs = {"wl-copy": "/bin/wl-copy", "wl-paste": "/bin/wl-paste"}
        which.side_effect = lambda command: programs.get(command)
        run.side_effect = [None, subprocess.CompletedProcess([], 0, stdout=b"wayland")]

        clipboard = PosixClipboard()
        clipboard.copy("local")
        self.assertEqual(clipboard.paste(), "wayland")

        self.assertEqual(which.call_count, 3)
        self.assertEqual(run.call_args_list[0].args[0], ("/bin/wl-copy",))
        self.assertEqual(run.call_args_list[1].args[0], ("/bin/wl-paste",))

    @patch("terminal_kernel.clipboard_posix.sys.stdout", new_callable=io.StringIO)
    @patch("terminal_kernel.clipboard_posix.shutil.which", return_value=None)
    def test_osc52_is_copy_fallback_and_has_no_reader(self, which, stdout):
        clipboard = PosixClipboard()
        clipboard.copy("a = b;")

        encoded = base64.b64encode(b"a = b;").decode("ascii")
        self.assertEqual(stdout.getvalue(), f"\x1b]52;c;{encoded}\x07")
        self.assertFalse(clipboard.can_paste)
        self.assertIsNone(clipboard.paste())
        self.assertEqual(which.call_count, 3)

    @patch("terminal_kernel.clipboard_posix.sys.stdout", new_callable=io.StringIO)
    @patch("terminal_kernel.clipboard_posix.subprocess.run", side_effect=subprocess.CalledProcessError(1, "clipboard"))
    @patch("terminal_kernel.clipboard_posix.shutil.which")
    def test_copy_falls_through_cached_tools_without_reprobing(self, which, run, stdout):
        which.side_effect = lambda command: f"/bin/{command}" if command in ("xclip", "wl-copy") else None
        clipboard = PosixClipboard()

        clipboard.copy("a = b;")

        self.assertEqual(which.call_count, 3)
        self.assertEqual(run.call_count, 2)
        self.assertTrue(stdout.getvalue().startswith("\x1b]52;c;"))


if __name__ == "__main__":
    unittest.main()
