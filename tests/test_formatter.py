"""Verify deterministic source whitespace and brace indentation formatting."""

import unittest

from code_editor.editing import Editor
from code_editor.formatter import format_source


class FormatterTests(unittest.TestCase):
    def test_collapses_blank_lines_and_interior_spaces_without_touching_strings(self):
        source = 'int  value   =   "a  b";\n\n\n//  keep  comment\n'
        self.assertEqual(
            format_source(source),
            'int value   = "a  b";\n\n//  keep  comment\n',
        )

    def test_snaps_brace_indentation_and_ignores_braces_in_literals_and_comments(self):
        source = '  void f(){\nif (true) {\nstd::cout << "}"; // {\n}\n  }\n'
        self.assertEqual(
            format_source(source),
            '  void f(){\n      if (true) {\n          std::cout << "}"; // {\n      }\n  }\n',
        )

    def test_format_is_one_undoable_edit_and_preserves_nearby_caret(self):
        editor = Editor()
        editor.replace_source("int  x=1;\n\n\n")
        editor.buffer.caret = editor.buffer.caret.__class__(0, 5)
        self.assertTrue(editor.format_source())
        self.assertEqual(editor.buffer.text, "int x=1;\n")
        self.assertEqual(len(editor.history.undo_stack), 2)
        editor.apply_history("undo")
        self.assertEqual(editor.buffer.text, "int  x=1;\n\n\n")


if __name__ == "__main__":
    unittest.main()
