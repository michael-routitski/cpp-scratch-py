"""Verify editor history, resize geometry, and incremental terminal commits."""

import unittest
from unittest.mock import Mock, patch
from pathlib import Path

from application.app import Application
from code_editor.buffer import Position, SourceBuffer
from code_editor.editing import Editor
from compiler.models import CompilerDriver, CompilerInventory, RunResult
from config.settings import get_source_template
from application.layout import screen_layout
from terminal_kernel.terminal_posix import PosixTerminal
from terminal_kernel.text import cell_width, fit_row
from terminal_kernel.types import Click, Cursor, Key, Span, Style, TerminalFrame, Wheel
from application.viewport import TextViewport
SOURCE_TEMPLATE = get_source_template()
class EditorTests(unittest.TestCase):
    def test_copy_cut_and_paste_whole_lines(self):
        editor = Editor(SourceBuffer(["  first", "middle", "  \t ", "last"], Position(0, 4)))
        editor.paste_line()
        self.assertIsNone(editor.copied_line)
        editor.copy_line()
        self.assertEqual(editor.copied_line, "  first")
        self.assertFalse(editor.history.undo_stack)

        editor.buffer.caret = Position(1, 3)
        editor.paste_line()
        self.assertEqual(editor.buffer.lines, ["  first", "middle", "  first", "  \t ", "last"])
        self.assertEqual(editor.buffer.caret, Position(2))
        editor.apply_history("undo")
        self.assertEqual(editor.buffer.caret, Position(1, 3))

        editor.buffer.caret = Position(2, 2)
        editor.paste_line()
        self.assertEqual(editor.buffer.lines, ["  first", "middle", "  first", "last"])
        editor.buffer.caret = Position(3, 3)
        editor.cut_line()
        self.assertEqual((editor.copied_line, editor.buffer.lines), ("last", ["  first", "middle", "  first"]))
        editor.apply_history("undo")
        self.assertEqual(editor.buffer.caret, Position(3, 3))

    def test_cut_first_line_and_copy_an_empty_line(self):
        editor = Editor(SourceBuffer(["", "last"]))
        editor.cut_line()
        self.assertEqual((editor.copied_line, editor.buffer.lines), ("", ["last"]))
        editor.paste_line()
        self.assertEqual(editor.buffer.lines, ["last", ""])
        editor.replace_source("only one line")
        editor.cut_line()
        self.assertEqual((editor.copied_line, editor.buffer.text), ("only one line", ""))
        editor.paste_line()
        self.assertEqual(editor.buffer.text, "only one line")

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
    def test_gutters_and_responsive_ratio(self):
        for columns in (40, 81, 95, 200):
            layout = screen_layout(24, columns, 1, 123)
            self.assertEqual(layout.source.width, columns // 2)
            self.assertEqual(layout.assembly.column, layout.source.width)
            self.assertEqual(layout.assembly.column + layout.assembly.width, columns)
            self.assertEqual(layout.source_text.column, 4)
            self.assertEqual(layout.assembly_text.width, layout.assembly.width - 5)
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
        output.replace(("first", "", "last", ""))
        output.scroll_lines(3, 20, 1)
        self.assertEqual(output.lines, ("first", "", "last"))
        self.assertEqual(output.top, 2)

class ScreenTests(unittest.TestCase):
    def make_application(self, width=40):
        terminal = Mock()
        terminal.size.return_value = (12, width)
        app = Application(terminal, Mock(), Mock())
        gcc = CompilerDriver("gcc", "14.2", Path("/usr/bin/g++"))
        app.selection.load(CompilerInventory((gcc,)))
        return app, gcc

    def test_headers_and_shortcuts_at_minimum_terminal_size(self):
        app, gcc = self.make_application()
        self.assertEqual(app.selection.selected, gcc)
        app.publish_result(RunResult(SOURCE_TEMPLATE, "g++ -std=c++17 -O0 -g", True, "Run"))

        page = app.compose_screen()
        rows = page.frame.rows
        self.assertEqual(len(rows), 12)
        self.assertTrue(all(len("".join(span.text for span in row)) == 40 for row in rows))
        self.assertTrue(all(span.text.isascii() for row in rows for span in row))
        self.assertIn("Compiler:", "".join(span.text for span in rows[-1]))
        header = rows[0]
        self.assertEqual(header[:2], (Span(" " * page.layout.source_gutter, Style.HEADER_ACTIVE), Span("Source ", Style.HEADER_ACTIVE)))
        self.assertNotIn("|", "".join(span.text for span in header))
        self.assertIn(Span("Assembly", Style.HEADER_INACTIVE), header)
        self.assertIn(Span("Output", Style.HEADER_INACTIVE), rows[page.layout.output.row - 2])
        self.assertIn(Span("Export ", Style.HEADER_INACTIVE), rows[page.layout.export_header])
        self.assertEqual(rows[-2][0], Span(" > ", Style.GUTTER_INACTIVE))
        self.assertTrue(rows[-1][0].text.startswith("Compiler:"))
        self.assertTrue(any(hit.action == "run" for hit in page.hits))

        app.router.focus = "source_controls"
        app.router.selected["source_controls"] = "clear"
        page = app.compose_screen()
        self.assertIn(Span("Source ", Style.HEADER_ACTIVE), page.frame.rows[0])
        self.assertTrue(any(span.style == Style.CLEAR_ACTIVE for span in page.frame.rows[0]))
        self.assertIn("[M]", "".join(span.text for span in page.frame.rows[0]))

        app.router.focus = "directory"
        page = app.compose_screen()
        self.assertIn(Span(" > ", Style.GUTTER_ACTIVE), page.frame.rows[-2])
        self.assertIn(Span("Export ", Style.HEADER_ACTIVE), page.frame.rows[page.layout.export_header])
        self.assertEqual(page.frame.cursor, Cursor(page.layout.export_field, page.layout.export.column + 3))
    def test_tab_edits_source_and_modified_tab_changes_focus(self):
        app, _ = self.make_application(120)
        page = app.compose_screen()
        groups = {name: row.controls for name, row in app.control_rows().items()}
        action = app.router.route(Key("tab"), groups, page)
        app.dispatch(action, page.layout, Mock())
        self.assertTrue(app.editor.buffer.text.startswith("\t#include"))
        self.assertEqual(app.router.focus, "source")
        app.router.route(Key("focus_right"), groups, page)
        self.assertEqual(app.router.focus, "assembly")
        page = app.compose_screen()
        self.assertIn(Span("Assembly", Style.HEADER_ACTIVE), page.frame.rows[0])
        self.assertIn(Span("Source ", Style.HEADER_INACTIVE), page.frame.rows[0])

    def test_footer_modes_toggle_help_and_info_back_to_compiler_options(self):
        app, _ = self.make_application(120)
        page = app.compose_screen()
        self.assertTrue("Compiler:" in "".join(span.text for span in page.frame.rows[-1]))
        worker = Mock()
        for key, expected in (("footer_help", "F1 Help"), ("footer_info", "Application path:")):
            action = app.router.route(Key(key), {}, page)
            app.dispatch(action, page.layout, worker)
            page = app.compose_screen()
            self.assertTrue("".join(span.text for span in page.frame.rows[-1]).startswith(expected))
            action = app.router.route(Key(key), {}, page)
            app.dispatch(action, page.layout, worker)
            page = app.compose_screen()
        self.assertIn("Compiler:", "".join(span.text for span in page.frame.rows[-1]))
    def test_gutter_follows_scroll_and_paste_starts_disabled(self):
        app, _ = self.make_application(120)
        app.assembly.replace(tuple(f"assembly line {n}" for n in range(1, 101)))
        app.assembly.top = 99
        page = app.compose_screen()
        line = page.frame.rows[page.layout.source.row]
        self.assertEqual(line[0], Span("  1 ", Style.GUTTER_ACTIVE))
        last_row = page.layout.assembly.row + page.layout.assembly.height - 1
        self.assertIn(Span(" 100 ", Style.GUTTER_INACTIVE), page.frame.rows[last_row])
        self.assertIn(Span("[Paste]", Style.HEADER_DISABLED_ACTIVE), page.frame.rows[0])
        self.assertFalse(any(hit.action == "paste" for hit in page.hits))
        app.editor.copy_line()
        self.assertTrue(any(hit.action == "paste" for hit in app.compose_screen().hits))
        click = Click(page.layout.source.row, 2)
        action = app.router.route(click, {}, page)
        app.dispatch(action, page.layout, Mock())
        self.assertEqual(app.editor.buffer.caret, Position())
    def test_mouse_wheel_scrolls_hovered_body_and_keeps_source_focus_and_caret(self):
        app, _ = self.make_application(120)
        lines = tuple(str(i) for i in range(20))
        app.assembly.replace(lines)
        app.output.replace(lines)
        page = app.compose_screen()
        layout = page.layout
        for rect in (layout.source, layout.assembly, layout.output):
            action = app.router.route(Wheel(rect.row, rect.column, 1), {}, page)
            app.dispatch(action, layout, Mock())
        self.assertEqual((app.composer.editor_view.top, app.assembly.top, app.output.top), (3, 3, 3))
        self.assertEqual(app.router.focus, "source")
        self.assertEqual(app.editor.buffer.caret, Position())
        self.assertIsNone(app.compose_screen().frame.cursor)
        app.dispatch(app.router.route(Key("right"), {}, page), layout, Mock())
        self.assertEqual(app.compose_screen().frame.cursor, Cursor(layout.source.row, layout.source_gutter + 1))
    def test_clipboard_shortcuts_use_source_actions_only_when_source_is_focused(self):
        app, _ = self.make_application(120)
        app.editor.replace_source("first\nsecond")
        page = app.compose_screen()
        groups = {name: row.controls for name, row in app.control_rows().items()}
        worker = Mock()

        app.router.focus = "directory"
        self.assertIsNone(app.router.route(Key("cut"), groups, page))
        self.assertIsNone(app.editor.copied_line)

        app.router.focus = "source"
        app.editor.buffer.caret = Position()
        app.editor.key(Key("shift_right"), page.layout.source.height)
        app.dispatch(app.router.route(Key("copy"), groups, page), page.layout, worker)
        self.assertEqual(app.editor.copied_line, "f")
        app.dispatch(app.router.route(Key("cut"), groups, page), page.layout, worker)
        self.assertEqual(app.editor.buffer.text, "irst\nsecond")

        app.router.focus = "source"
        app.editor.buffer.caret = Position()
        app.dispatch(app.router.route(Key("paste"), groups, page), page.layout, worker)
        self.assertEqual(app.editor.buffer.text, "first\nsecond")
class PresentationTests(unittest.TestCase):
    def test_alt_arrow_sequences_and_literal_tab(self):
        window = Mock()
        window.get_wch.side_effect = ["\t", *"\x1b[1;3C", *"\x1b[1;3B", "\x1b", "x"]
        terminal = PosixTerminal(window, {})
        self.assertEqual(terminal.poll(), Key("tab"))
        self.assertEqual(terminal.poll(), Key("focus_right"))
        self.assertEqual(terminal.poll(), Key("focus_down"))
        self.assertIsNone(terminal.poll())
        self.assertEqual(terminal.poll(), Key("text", "x"))

    def test_ctrl_alt_clipboard_in_legacy_and_extended_encodings(self):
        window = Mock()
        sequences = (
            ("cut", "\x18", "[120;7u", "[27;7;120~"),
            ("copy", "\x03", "[99;7u", "[27;7;99~"),
            ("paste", "\x16", "[118;7u", "[27;7;118~"),
        )
        terminal = PosixTerminal(window, {})
        for action, *suffixes in sequences:
            for suffix in suffixes:
                with self.subTest(action=action, suffix=suffix):
                    window.get_wch.side_effect = list("\x1b" + suffix)
                    self.assertEqual(terminal.poll(), Key(action))
        window.get_wch.side_effect = ["\x03"]
        self.assertEqual(terminal.poll(), Key("quit"))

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
