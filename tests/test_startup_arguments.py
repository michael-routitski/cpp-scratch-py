"""Exercise command-line source loading, mirror startup, and validation."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from application.app import Application
from application.startup import StartupError, apply_startup, parse_startup
from file_kernel.file_posix import PosixFiles
from persistence.state import Persistence
from terminal_kernel.types import Key


class StartupArgumentsTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        self.source = self.root / "file with spaces.cpp"
        self.source.write_text("int main() { return 1; }\n", encoding="utf-8")
        self.files = PosixFiles()
        self.terminal = Mock()
        self.terminal.size.return_value = (24, 120)

    def app_with_saved_source(self):
        Persistence(self.files, self.root).save_source("saved session")
        return Application(self.terminal, self.files, Mock(), state_dir=self.root)

    def test_plain_file_overrides_saved_source_and_remains_editable(self):
        app = self.app_with_saved_source()
        apply_startup(app, parse_startup([str(self.source)], self.files), self.files)
        self.assertEqual(app.editor.buffer.text, self.source.read_text())
        self.assertFalse(app.mirror.connected)
        app.editor.key(Key("text", "// edited\n"), 10)
        self.assertTrue(app.editor.buffer.text.startswith("// edited\n"))
        self.assertEqual(self.source.read_text(), "int main() { return 1; }\n")

    def test_mirror_connects_and_detects_external_changes(self):
        app = self.app_with_saved_source()
        options = parse_startup(["--mirror", str(self.source)], self.files)
        apply_startup(app, options, self.files)
        self.assertTrue(app.mirror.connected)
        self.assertEqual(app.mirror.target, self.source)
        self.assertEqual(app.editor.buffer.text, self.source.read_text())
        actions = {control.action: control.enabled for control in app.control_rows()["source_controls"].controls}
        self.assertTrue(actions["run"])
        self.assertFalse(actions["clear"])
        self.source.write_text("int main() { return 42; }\n", encoding="utf-8")
        self.assertTrue(app.mirror.poll(self.files, app.editor))
        self.assertEqual(app.editor.buffer.text, self.source.read_text())
        app.mirror.disconnect()
        self.assertFalse(app.mirror.connected)

    def test_no_file_and_mirror_alone_restore_existing_state(self):
        for args in ([], ["--mirror"]):
            with self.subTest(args=args):
                app = self.app_with_saved_source()
                options = parse_startup(args, self.files)
                apply_startup(app, options, self.files)
                self.assertEqual(app.editor.buffer.text, "saved session")
                self.assertFalse(app.mirror.connected)

    def test_invalid_inputs_exit_before_opening_curses(self):
        main = Path(__file__).resolve().parents[1] / "main.py"
        for arg, message in (("bad.txt", ".cpp extension"), (str(self.root / "missing.cpp"), "cannot open"),
                             (str(self.root), ".cpp extension")):
            with self.subTest(arg=arg):
                result = subprocess.run([sys.executable, str(main), arg], capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr)
                self.assertNotIn("Traceback", result.stderr)
        bad_utf8 = self.root / "bad.cpp"
        bad_utf8.write_bytes(b"\xff")
        result = subprocess.run([sys.executable, str(main), str(bad_utf8)], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("cannot open", result.stderr)

    def test_file_removed_before_mirror_connection_fails_cleanly(self):
        options = parse_startup([str(self.source), "--mirror"], self.files)
        self.source.unlink()
        app = self.app_with_saved_source()
        with self.assertRaises(StartupError):
            apply_startup(app, options, self.files)


if __name__ == "__main__":
    unittest.main()
