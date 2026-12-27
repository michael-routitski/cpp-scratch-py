"""Verify editor history, resize geometry, and incremental terminal commits."""

import unittest
from unittest.mock import Mock, patch
from pathlib import Path

from app import Application
from code_editor.buffer import SOURCE_TEMPLATE, Position
from code_editor.editing import Editor
from compiler.models import CompilerDriver, CompilerInventory, RunResult
from layout import screen_layout
from terminal_kernel.terminal_posix import PosixTerminal
from terminal_kernel.text import cell_width, fit_row
from terminal_kernel.types import Cursor, Key, Span, Style, TerminalFrame
from viewport import TextViewport


class EditorTests(unittest.TestCase):
    def test_new_source_reset_and_clear_are_undoable(self):
        editor = Editor.new_scratchpad()
        self.assertEqual(editor.buffer.text, SOURCE_TEMPLATE)
        self.assertFalse(editor.history.undo_stack)
        editor.key(Key("text", "// comment\n"), 10)
        edited = editor.buffer.text
        editor.reset()
        self.assertEqual((editor.buffer.text, editor.buffer.caret), (SOURCE_TEMPLATE, Position()))
        editor.apply_history("undo")
        self.assertEqual((editor.buffer.text, editor.buffer.caret), (edited, Position(1, 0)))
        editor.apply_history("redo")
        editor.clear()
        self.assertEqual((editor.buffer.text, editor.buffer.caret), ("", Position()))
        editor.apply_history("undo")
        self.assertEqual(editor.buffer.text, SOURCE_TEMPLATE)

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

    def test_non_ascii_is_rendered_and_clipped_as_ascii(self):
        rows = fit_row((Span("a界b"),), 7, 1)
        visible = "".join(span.text for span in rows)
        self.assertEqual(visible, r"\u754cb")
        self.assertEqual(cell_width(visible), 7)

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


class ScreenTests(unittest.TestCase):
    def test_headers_rules_and_shortcuts_at_minimum_terminal_size(self):
        terminal = Mock()
        terminal.size.return_value = (12, 40)
        app = Application(terminal, Mock(), Mock())
        gcc = CompilerDriver("gcc", "14.2", Path("/usr/bin/g++"))
        app.selection.load(CompilerInventory((gcc,)))
        self.assertEqual(app.selection.selected, gcc)
        app.publish_result(RunResult(SOURCE_TEMPLATE, "g++ -std=c++17 -O0 -g", True, "Run"))

        page = app.compose_screen()
        rows = page.frame.rows
        self.assertEqual(len(rows), 12)
        self.assertTrue(all(len("".join(span.text for span in row)) == 40 for row in rows))
        self.assertTrue(all(span.text.isascii() for row in rows for span in row))
        self.assertEqual(rows[0][0], Span("Compiler: ", Style.LABEL))
        self.assertEqual(rows[1][0], Span("gcc options: ", Style.LABEL))
        self.assertEqual(rows[2], (Span("-" * 40),))
        self.assertEqual(rows[3][0], Span("Source ", Style.HEADER_TITLE_FOCUS))
        self.assertIn(Span("|", Style.HEADER), rows[3])
        self.assertIn(Span("Assembly", Style.HEADER_TITLE), rows[3])
        self.assertEqual(rows[page.layout.output.row - 2][0], Span("Output", Style.HEADER_TITLE))
        self.assertEqual(rows[page.layout.export_header][0], Span("Export md to dir ", Style.HEADER_TITLE))
        self.assertEqual(rows[-2], (Span("-" * 40),))
        self.assertTrue(rows[-1][0].text.startswith("F5 Run | F10/Ctrl+C Quit"))
        self.assertTrue(any(hit.action == "run" for hit in page.hits))

        app.router.focus = "source_controls"
        app.router.selected["source_controls"] = "clear"
        page = app.compose_screen()
        self.assertEqual(page.frame.rows[3][0], Span("Source ", Style.HEADER_TITLE))
        self.assertIn(Span("[Clear]", Style.HEADER_FOCUS), page.frame.rows[3])


class PresentationTests(unittest.TestCase):
    @patch("terminal_kernel.terminal_posix.curses.doupdate")
    @patch("terminal_kernel.terminal_posix.curses.curs_set")
    def test_typing_stages_only_the_changed_row_and_commits_once(self, cursor_visibility, commit):
        window = Mock()
        window.getmaxyx.return_value = (3, 6)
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
