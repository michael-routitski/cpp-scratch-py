"""Verify keyboard source selection, selected-text clipboard actions, and rendering."""

import unittest
from unittest.mock import Mock

from application.app import Application
from code_editor.view import source_controls
from code_editor.buffer import Position, SourceBuffer
from code_editor.editing import Editor
from config.settings import Style
from terminal_kernel.terminal_posix import PosixTerminal
from terminal_kernel.types import Key


class SelectionEditingTests(unittest.TestCase):
    def test_shift_vertical_selection_is_linear_and_covers_intermediate_lines(self):
        editor = Editor(SourceBuffer(["alpha", "beta", "gamma"]))
        editor.buffer.caret = Position(0, 2)
        editor.key(Key("shift_down"), 10)
        editor.key(Key("shift_down"), 10)

        self.assertEqual(editor.selection_range, (Position(0, 2), Position(2, 2)))
        self.assertEqual(editor.buffer.text_between(*editor.selection_range), "pha\nbeta\nga")
        self.assertEqual(editor.copy_selection(), "pha\nbeta\nga")

    def test_paste_replaces_selection_and_cut_is_undoable(self):
        editor = Editor(SourceBuffer(["alpha", "beta", "gamma"]))
        editor.buffer.caret = Position(0, 2)
        editor.key(Key("shift_down"), 10)
        editor.key(Key("shift_down"), 10)
        self.assertTrue(editor.paste_selection("X\nY"))
        self.assertEqual(editor.buffer.text, "alX\nYmma")
        self.assertIsNone(editor.selection_range)
        editor.apply_history("undo")
        self.assertEqual(editor.buffer.text, "alpha\nbeta\ngamma")

    def test_copy_and_cut_without_a_selection_do_nothing(self):
        editor = Editor(SourceBuffer(["alpha"]))
        self.assertIsNone(editor.copy_selection())
        self.assertIsNone(editor.cut_selection())
        controls = {control.action: control.enabled for control in source_controls(editor, True)}
        self.assertFalse(controls["copy"])
        self.assertFalse(controls["cut"])
        self.assertFalse(controls["paste"])

    def test_multiline_paste_text_is_one_complete_undoable_edit(self):
        editor = Editor(SourceBuffer(["before after"]))
        editor.buffer.caret = Position(0, 7)
        pasted = "using MaskT = uint64_t;\nconst uint8_t out_dec = 1;\nreturn out_dec;"

        editor.key(Key("paste_text", pasted), 10)

        self.assertEqual(editor.buffer.text, "before using MaskT = uint64_t;\nconst uint8_t out_dec = 1;\nreturn out_dec;after")
        self.assertEqual(len(editor.history.undo_stack), 1)
        editor.apply_history("undo")
        self.assertEqual(editor.buffer.text, "before after")


class SelectionPresentationTests(unittest.TestCase):
    def test_selected_source_text_uses_selection_style(self):
        terminal = Mock()
        terminal.size.return_value = (24, 120)
        app = Application(terminal, Mock(), Mock())
        app.editor.replace_source("alpha\nbeta")
        app.editor.buffer.caret = Position(0, 1)
        app.editor.key(Key("shift_down"), 10)
        page = app.compose_screen()
        source_rows = page.frame.rows[page.layout.source.row:page.layout.source.row + 2]

        self.assertTrue(any(span.style == Style.SELECTION for row in source_rows for span in row))

    def test_shift_arrow_escape_sequences_are_decoded(self):
        window = Mock()
        terminal = PosixTerminal(window, {})
        for direction, suffix in (("left", "D"), ("right", "C"), ("up", "A"), ("down", "B")):
            with self.subTest(direction=direction):
                window.get_wch.side_effect = list(f"\x1b[1;2{suffix}")
                self.assertEqual(terminal.poll(), Key(f"shift_{direction}"))


if __name__ == "__main__":
    unittest.main()
