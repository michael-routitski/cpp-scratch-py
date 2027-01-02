"""Verify the application shares clipboard text across editing surfaces."""

import unittest
from unittest.mock import Mock

from application.app import Application
from application.input_router import Action
from code_editor.buffer import Position
from terminal_kernel.types import Key


class ApplicationClipboardTests(unittest.TestCase):
    def setUp(self):
        self.terminal = Mock()
        self.terminal.size.return_value = (24, 120)
        self.app = Application(self.terminal, Mock(), Mock())

    def test_source_copy_updates_internal_and_terminal_clipboards(self):
        self.app.editor.replace_source("copy me")
        self.app.editor.selection_anchor = Position(0, 0)
        self.app.editor.buffer.caret = Position(0, 7)

        self.app.dispatch(Action("activate", "copy"), None, Mock())

        self.assertEqual(self.app.clipboard.text, "copy me")
        self.terminal.copy_to_clipboard.assert_called_once_with("copy me")

    def test_external_paste_updates_internal_clipboard_and_source(self):
        self.terminal.can_paste_from_clipboard = True
        self.terminal.paste_from_clipboard.return_value = "external text"
        self.app.editor.replace_source("")

        self.app.dispatch(Action("activate", "paste"), None, Mock())

        self.assertEqual(self.app.editor.buffer.text, "external text")
        self.assertEqual(self.app.clipboard.text, "external text")

    def test_bitcalc_expression_shortcuts_use_the_shared_clipboard(self):
        editor = self.app.tools.bitcalc.state.expression
        editor.replace_source("a = b;")
        editor.selection_anchor = Position(0, 0)
        editor.buffer.caret = Position(0, 6)

        self.app.dispatch(Action("bitcalc_expression", key=Key("copy")), None, Mock())

        self.assertEqual(self.app.clipboard.text, "a = b;")
        self.terminal.copy_to_clipboard.assert_called_once_with("a = b;")

    def test_internal_clipboard_remains_paste_fallback(self):
        self.app.clipboard.copy("saved text")
        self.terminal.paste_from_clipboard.return_value = None

        self.app.dispatch(Action("activate", "paste"), None, Mock())

        self.assertIn("saved text", self.app.editor.buffer.text)
        self.assertEqual(self.app.clipboard.text, "saved text")

    def test_path_fields_accept_terminal_native_multiline_paste(self):
        export_path = "/tmp/output file.md"
        mirror_path = "/tmp/source file.cpp"

        self.app.dispatch(Action("directory", key=Key("paste_text", export_path)), None, Mock())
        self.app.dispatch(Action("mirror_path", key=Key("paste_text", mirror_path)), None, Mock())

        self.assertEqual(self.app.export.directory, export_path)
        self.assertEqual(self.app.mirror.path, mirror_path)

    def test_path_fields_accept_shared_clipboard_paste_shortcut(self):
        self.terminal.paste_from_clipboard.return_value = "/tmp/copied path"

        self.app.dispatch(Action("directory", key=Key("paste")), None, Mock())
        self.app.dispatch(Action("mirror_path", key=Key("paste")), None, Mock())

        self.assertEqual(self.app.export.directory, "/tmp/copied path")
        self.assertEqual(self.app.mirror.path, "/tmp/copied path")


if __name__ == "__main__":
    unittest.main()
