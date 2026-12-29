"""Verify source token colors, shared content text, and matching bracket emphasis."""

import unittest

from asm_display.highlight import highlight_assembly
from code_editor.buffer import Position, SourceBuffer
from code_editor.editing import Editor
from code_editor.highlight import highlight_line
from code_editor.view import EditorView
from config.settings import Style


class SourceHighlightTests(unittest.TestCase):
    def test_source_tokens_have_the_requested_styles(self):
        spans = highlight_line('namespace demo { int32_t value = "text"; // note')
        styles = {span.text: span.style for span in spans}
        self.assertEqual(styles["namespace"], Style.KEYWORD)
        self.assertEqual(styles["{"], Style.BRACE)
        self.assertEqual(styles["int32_t"], Style.TYPE)
        self.assertEqual(styles['"text"'], Style.STRING)
        self.assertEqual(styles[";"], Style.SEMICOLON)
        self.assertEqual(styles["// note"], Style.COMMENT)

    def test_matching_closing_bracket_is_full_brightness_style(self):
        editor = Editor(SourceBuffer(["int main() {", "    return 0;", "}"]))
        editor.buffer.caret = Position(0, 11)
        rows, _ = EditorView().render(editor, 40, 3)
        self.assertIn(("}", Style.MATCHING_BRACKET), {(span.text, span.style) for span in rows[2]})

    def test_brackets_inside_strings_and_comments_are_not_matched(self):
        editor = Editor(SourceBuffer(['const char* text = "{";', "// }", "}"]))
        editor.buffer.caret = Position(0, 20)
        rows, _ = EditorView().render(editor, 40, 3)
        self.assertNotIn(Style.MATCHING_BRACKET, {span.style for span in rows[2]})

    def test_read_only_assembly_fallback_uses_shared_content_style(self):
        spans = highlight_assembly("mov %eax, %ebx")
        self.assertIn(Style.CONTENT, {span.style for span in spans})


if __name__ == "__main__":
    unittest.main()
