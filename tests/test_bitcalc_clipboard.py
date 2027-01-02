"""Verify Bit Calc expression and whole-pane clipboard exports."""

import unittest
from unittest.mock import Mock

from application.app import Application
from application.screen import numbered_rows
from config.settings import Style
from terminal_kernel.types import Click, Span
from tools_display.bitcalc import register_value


class BitCalcClipboardTests(unittest.TestCase):
    def setUp(self):
        terminal = Mock()
        terminal.size.return_value = (24, 120)
        self.app = Application(terminal, Mock(), Mock())
        self.app.tools.switch("bitcalc")
        self.app.maximized_pane = "tools"
        self.app.tools.bitcalc.state.expression.replace_source("a = b;\n r = a;")
        self.app.tools.bitcalc.state.registers[0][-2:] = [True, True]

    def click(self, action):
        page = self.app.compose_screen()
        hit = next(hit for hit in page.hits if hit.action == action)
        routed = self.app.router.route(Click(hit.rect.row, hit.rect.column), {}, page)
        self.app.dispatch(routed, page.layout, Mock())

    def test_code_header_tracks_tools_header_background_when_inactive(self):
        view = self.app.tools.bitcalc
        rows, _, _ = view.render(
            80, 16, False, header_style=Style.HEADER_INACTIVE,
            button_style=Style.HEADER_INACTIVE,
        )

        self.assertTrue(all(span.style == Style.HEADER_INACTIVE for span in rows[9]))

    def test_gutter_numbers_only_code_lines_from_one(self):
        lines = tuple((Span(f"line {index}", Style.CONTENT),) for index in range(12))
        numbered = tuple(numbered_rows(
            lines, 0, 12, 4, True, first_numbered_row=10, number_count=2,
            row_backgrounds={9: Style.HEADER_INACTIVE},
        ))

        self.assertTrue(all(not row[0].text.strip() for row in numbered[:10]))
        self.assertEqual(numbered[9][0].style, Style.HEADER_INACTIVE)
        self.assertEqual(numbered[10][0].text.strip(), "1")
        self.assertEqual(numbered[11][0].text.strip(), "2")

    def test_copy_buttons_export_expression_and_full_register_snapshot(self):
        spans = self.app.tools.bitcalc.row_at(9, None)[0]
        rendered = "".join(span.text for span in spans)
        self.assertIn("Code:    [Copy] [Copy All]", rendered)
        self.assertEqual(spans[0].style, Style.HEADER_ACTIVE)
        self.assertEqual(spans[1].style, Style.HEADER_DISABLED_ACTIVE)

        self.click("bitcalc_copy_expression")
        self.click("bitcalc_copy_all")

        calls = self.app.terminal.copy_to_clipboard.call_args_list
        self.assertEqual(calls[0].args[0], "a = b;\n r = a;")
        copied = calls[1].args[0]
        self.assertIn("a: 0b00000000'00000000'00000000'00000000'00000000'00000000'00000000'00000011 (=3)", copied)
        self.assertIn("\n\na = b;", copied)
        self.assertNotIn("[X]", copied)
        self.assertNotIn("Code:", copied)
        self.assertEqual(register_value(self.app.tools.bitcalc.state.registers[0]), 3)
        self.assertEqual(copied, self.app.tools.bitcalc.state.copy_all_text())


if __name__ == "__main__":
    unittest.main()
