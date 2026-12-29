"""Verify shared pane-boundary resizing and its terminal shortcut decoding."""

import unittest
from unittest.mock import Mock

from application.app import Application
from application.input_router import Action
from application.layout import PaneSizing, minimum_split_widths, screen_layout
from config.settings import APPEARANCES, Style
from terminal_kernel.terminal_posix import PosixTerminal
from terminal_kernel.types import Click, Key


class PaneSizingTests(unittest.TestCase):
    def test_vertical_boundary_resizes_top_and_middle_rows_together(self):
        sizing = PaneSizing()
        initial = screen_layout(24, 120, sizing=sizing)
        sizing.resize_vertical("down", initial.available_rows)
        resized = screen_layout(24, 120, sizing=sizing)

        self.assertEqual(resized.source.height, initial.source.height + 1)
        self.assertEqual(resized.assembly.height, initial.assembly.height + 1)
        self.assertEqual(resized.output.height, initial.output.height - 1)
        self.assertEqual(resized.includes.height, initial.includes.height - 1)

    def test_horizontal_boundary_resizes_every_left_and_right_pane(self):
        sizing = PaneSizing()
        initial = screen_layout(24, 120, sizing=sizing)
        sizing.resize_horizontal("right", 120, 20, 20)
        resized = screen_layout(24, 120, sizing=sizing)

        self.assertEqual(resized.source.width, initial.source.width + 4)
        self.assertEqual(resized.output.width, resized.source.width)
        self.assertEqual(resized.mirror.width, resized.source.width)
        self.assertEqual(resized.assembly.column, resized.source.width)
        self.assertEqual(resized.includes.column, resized.source.width)
        self.assertEqual(resized.export.column, resized.source.width)


class ResizeInputTests(unittest.TestCase):
    def test_shift_alt_and_shift_ctrl_arrows_decode_to_resize_actions(self):
        window = Mock()
        terminal = PosixTerminal(window, {})
        for modifier, action in ((4, "resize_alt"), (6, "resize_ctrl")):
            for direction, suffix in (("up", "A"), ("down", "B"), ("right", "C"), ("left", "D")):
                with self.subTest(modifier=modifier, direction=direction):
                    window.get_wch.side_effect = list(f"\x1b[1;{modifier}{suffix}")
                    self.assertEqual(terminal.poll(), Key(f"{action}_{direction}"))

    def test_modified_arrow_parser_accepts_extra_terminal_parameters_and_alt_escape_prefix(self):
        window = Mock()
        terminal = PosixTerminal(window, {})
        window.get_wch.side_effect = list("\x1b\x1b[1;4;1C")
        self.assertEqual(terminal.poll(), Key("resize_alt_right"))

        window.get_wch.side_effect = list("\x1b[1;6:1D")
        self.assertEqual(terminal.poll(), Key("resize_ctrl_left"))

    def test_bottom_panes_ignore_vertical_resize_and_horizontal_resize_is_shared(self):
        terminal = Mock()
        terminal.size.return_value = (24, 120)
        app = Application(terminal, Mock(), Mock())
        page = app.compose_screen()
        app.router.focus = "mirror_path"
        app.dispatch(Action("resize", "alt_down"), page.layout, Mock())
        self.assertIsNone(app.pane_sizing.upper_rows)

        app.router.focus = "save"
        app.dispatch(Action("resize", "ctrl_left"), page.layout, Mock())
        resized = app.compose_screen().layout
        self.assertEqual(resized.output.width, resized.mirror.width)
        self.assertEqual(resized.includes.width, resized.export.width)
        self.assertEqual(resized.includes.column, resized.output.width)

    def test_header_buttons_resize_through_the_same_actions_as_modified_arrows(self):
        terminal = Mock()
        terminal.size.return_value = (24, 120)
        app = Application(terminal, Mock(), Mock())
        page = app.compose_screen()

        self.assertIn("< >", "".join(span.text for span in page.frame.rows[page.layout.assembly.row - 1]))
        self.assertIn("^ v", "".join(span.text for span in page.frame.rows[page.layout.includes.row - 2]))
        self.assertTrue(APPEARANCES[Style.RESIZE_BUTTON_INACTIVE].bold)
        self.assertTrue(APPEARANCES[Style.RESIZE_BUTTON_ACTIVE].bold)

        left = next(hit for hit in page.hits if hit.action == "resize_ctrl_left")
        action = app.router.route(Click(left.rect.row, left.rect.column), {}, page)
        self.assertEqual(action.name, "resize")
        self.assertEqual(action.value, "ctrl_left")
        width_before = page.layout.source.width
        app.dispatch(action, page.layout, Mock())
        self.assertEqual(app.compose_screen().layout.source.width, max(60, width_before - 4))

        page = app.compose_screen()
        up = next(hit for hit in page.hits if hit.action == "resize_ctrl_up")
        action = app.router.route(Click(up.rect.row, up.rect.column), {}, page)
        self.assertEqual((action.name, action.value), ("resize", "ctrl_up"))

    def test_horizontal_resize_keeps_left_at_half_and_double_clicks_have_shortcuts(self):
        terminal = Mock()
        terminal.size.return_value = (24, 120)
        app = Application(terminal, Mock(), Mock())
        page = app.compose_screen()
        left = next(hit for hit in page.hits if hit.action == "resize_ctrl_left")
        app.dispatch(app.router.route(Click(left.rect.row, left.rect.column, double=True), {}, page), page.layout, Mock())
        self.assertEqual(app.compose_screen().layout.source.width, 60)

        right = next(hit for hit in page.hits if hit.action == "resize_ctrl_right")
        app.dispatch(app.router.route(Click(right.rect.row, right.rect.column), {}, page), page.layout, Mock())
        page = app.compose_screen()
        self.assertEqual(page.layout.source.width, 64)
        left = next(hit for hit in page.hits if hit.action == "resize_ctrl_left")
        action = app.router.route(Click(left.rect.row, left.rect.column, double=True), {}, page)
        self.assertEqual(action.value, "ctrl_left_center")
        app.dispatch(action, page.layout, Mock())
        self.assertEqual(app.compose_screen().layout.source.width, 60)

        for _ in range(30):
            page = app.compose_screen()
            right = next(hit for hit in page.hits if hit.action == "resize_ctrl_right")
            app.dispatch(app.router.route(Click(right.rect.row, right.rect.column), {}, page), page.layout, Mock())
        page = app.compose_screen()
        minimum_right = minimum_split_widths(
            len(app.editor.buffer.lines), len(app.assembly.lines),
            len(app.output.lines), len(app.includes.entries),
        )[1]
        self.assertEqual(page.layout.assembly.width, minimum_right)

    def test_vertical_double_clicks_center_or_minimize_middle_panes(self):
        terminal = Mock()
        terminal.size.return_value = (24, 120)
        app = Application(terminal, Mock(), Mock())
        page = app.compose_screen()

        up = next(hit for hit in page.hits if hit.action == "resize_ctrl_up")
        action = app.router.route(Click(up.rect.row, up.rect.column, double=True), {}, page)
        self.assertEqual(action.value, "ctrl_up_center")
        app.dispatch(action, page.layout, Mock())
        centered_page = app.compose_screen()
        centered = centered_page.layout
        self.assertEqual(centered.source.height + 1, centered.available_rows // 2)

        down = next(hit for hit in centered_page.hits if hit.action == "resize_ctrl_down")
        action = app.router.route(Click(down.rect.row, down.rect.column, double=True), {}, centered_page)
        self.assertEqual(action.value, "ctrl_down_min")
        app.dispatch(action, centered, Mock())
        minimized = app.compose_screen().layout
        self.assertEqual((minimized.output.height, minimized.includes.height), (1, 1))


if __name__ == "__main__":
    unittest.main()
