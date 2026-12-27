"""Verify editor history, resize geometry, and incremental terminal commits."""

import unittest
from unittest.mock import Mock, patch

from code_editor.buffer import Position
from code_editor.editing import Editor
from layout import screen_layout
from terminal_kernel.terminal_posix import PosixTerminal
from terminal_kernel.text import cell_width, fit_row
from terminal_kernel.types import Cursor, Key, Span, Style, TerminalFrame
from viewport import TextViewport


class EditorTests(unittest.TestCase):
    def test_multiline_history_restores_the_caret_and_discards_redo(self):
        editor = Editor()
        editor.key(Key("text", "0b101"), 10)
        editor.key(Key("home"), 10)
        editor.replace(Position(), Position(), "#include <cstdio>\n")
        self.assertEqual(editor.buffer.caret, Position(1, 0))
        editor.apply_history("undo")
        self.assertEqual((editor.buffer.text, editor.buffer.caret), ("0b101", Position()))
        editor.apply_history("redo")
        self.assertEqual(editor.buffer.text, "#include <cstdio>\n0b101")
        editor.apply_history("undo")
        editor.key(Key("text", "x"), 10)
        self.assertFalse(editor.history.redo_stack)
        self.assertEqual(editor.buffer.text, "x0b101")


class LayoutTests(unittest.TestCase):
    def test_divider_and_responsive_ratio(self):
        for columns in (40, 81, 95, 200):
            layout = screen_layout(24, columns)
            self.assertEqual(layout.source.width, (columns - 1) * 3 // 5)
            self.assertEqual(layout.assembly.column, layout.source.width + 1)
            self.assertEqual(layout.assembly.column + layout.assembly.width, columns)
        self.assertIsNone(screen_layout(11, 81))

    def test_wide_glyphs_are_clipped_in_cells(self):
        rows = fit_row((Span("a界b"),), 2, 2)
        visible = "".join(span.text for span in rows)
        self.assertEqual(visible, " b")
        self.assertEqual(cell_width(visible), 2)

    def test_viewports_scroll_independently_and_clamp_after_resize(self):
        assembly = TextViewport()
        output = TextViewport()
        lines = ("0123456789", "row1", "row2")
        assembly.replace(lines)
        output.replace(lines)
        output.scroll("end", 4, 1)
        output.scroll("right", 4, 1)
        self.assertEqual((assembly.top, assembly.left), (0, 0))
        self.assertEqual((output.top, output.left), (2, 1))
        output.rows(20, 10)
        self.assertEqual((output.top, output.left), (0, 0))


class PresentationTests(unittest.TestCase):
    @patch("terminal_kernel.terminal_posix.curses.doupdate")
    @patch("terminal_kernel.terminal_posix.curses.curs_set")
    def test_typing_stages_only_the_changed_row_and_commits_once(self, cursor_visibility, commit):
        window = Mock()
        window.getmaxyx.return_value = (3, 6)
        window.encoding = "UTF-8"
        terminal = PosixTerminal(window, {Style.NORMAL: 0})
        before = TerminalFrame(3, 6, ((Span("menu  "),), (Span("abc   "),), (Span("save  "),)), Cursor(1, 3))
        after = TerminalFrame(3, 6, (before.rows[0], (Span("ab    "),), before.rows[2]), Cursor(1, 2))
        terminal.present(before)
        commit.reset_mock()
        window.reset_mock()
        terminal.present(after)
        window.erase.assert_not_called()
        window.addstr.assert_called_once_with(1, 0, "ab    ", 0)
        window.noutrefresh.assert_called_once()
        commit.assert_called_once()
        terminal.present(after)
        commit.assert_called_once()

        window.reset_mock()
        commit.reset_mock()
        terminal.present(TerminalFrame(3, 6, after.rows, Cursor(1, 1)))
        window.addstr.assert_not_called()
        window.move.assert_called_once_with(1, 1)
        commit.assert_called_once()
        cursor_visibility.assert_called_once_with(1)


if __name__ == "__main__":
    unittest.main()
