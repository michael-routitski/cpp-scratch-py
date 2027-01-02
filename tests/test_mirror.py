"""Verify external-file mirroring, read-only source state, and footer layout."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from application.app import Application
from application.input_router import Action
from code_editor.editing import Editor
from config.settings import Style
from file_kernel.file_posix import PosixFiles
from mirror.view import MirrorView
from terminal_kernel.types import Key


class MirrorViewTests(unittest.TestCase):
    def test_connect_reads_file_and_poll_replaces_without_history(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "main.cpp"
            path.write_text("first\n", encoding="utf-8")
            files = PosixFiles()
            editor = Editor()
            mirror = MirrorView()
            mirror.path = str(path)

            self.assertTrue(mirror.connect(files, Path.cwd(), editor))
            self.assertTrue(mirror.connected)
            self.assertEqual(editor.buffer.text, "first\n")
            self.assertFalse(editor.history.undo_stack)

            path.write_text("second\n", encoding="utf-8")
            self.assertTrue(mirror.poll(files, editor))
            self.assertEqual(editor.buffer.text, "second\n")
            self.assertFalse(editor.history.undo_stack)

    def test_disconnect_clears_path_and_connection_state(self):
        mirror = MirrorView()
        mirror.path = "main.cpp"
        mirror.connected = True
        mirror.target = Path("/tmp/main.cpp")
        mirror.disconnect()
        self.assertEqual((mirror.path, mirror.target, mirror.stamp, mirror.connected), ("", None, None, False))


class MirrorApplicationTests(unittest.TestCase):
    def make_application(self):
        terminal = Mock()
        terminal.size.return_value = (16, 120)
        return Application(terminal, Mock(), Mock())

    def test_footer_is_split_and_connected_mode_disables_source_edits(self):
        app = self.make_application()
        page = app.compose_screen()
        self.assertEqual(page.layout.export.width + page.layout.mirror.width, 120)
        self.assertEqual(page.layout.export.width, 60)
        self.assertEqual(page.layout.mirror.column, 0)
        self.assertEqual(page.layout.export.column, 60)

        app.mirror.path = "main.cpp"
        app.mirror.connected = True
        rows = app.control_rows()
        source_actions = {control.action: control.enabled for control in rows["source_controls"].controls}
        self.assertTrue(source_actions["run"])
        self.assertTrue(all(not enabled for action, enabled in source_actions.items() if action != "run"))
        app.router.focus = "mirror"
        page = app.compose_screen()
        self.assertIn("Mirror Enabled", "".join(span.text for span in page.frame.rows[page.layout.mirror_header]))
        self.assertIn(Style.MIRROR_ENABLED, {span.style for span in page.frame.rows[page.layout.mirror_header]})

    def test_connected_source_ignores_edits_and_include_insertions(self):
        app = self.make_application()
        original = app.editor.buffer.text
        app.mirror.connected = True
        app.dispatch(Action("source", key=Key("text", "x")), app.compose_screen().layout, Mock())
        self.assertEqual(app.editor.buffer.text, original)
        app.tools.includes.refresh(app.editor)
        app.tools.includes.select_name("cstdio")
        app.dispatch(Action("tools", key=Key("enter")), app.compose_screen().layout, Mock())
        self.assertNotIn("#include <cstdio>", app.editor.buffer.text)

    def test_mirror_change_queues_the_same_run_entry_point(self):
        app = self.make_application()
        app.mirror_run_pending = True
        worker = Mock()
        app.start_run = Mock()
        app.start_pending_mirror_run(worker)
        app.start_run.assert_called_once_with(worker)
        self.assertFalse(app.mirror_run_pending)


if __name__ == "__main__":
    unittest.main()
