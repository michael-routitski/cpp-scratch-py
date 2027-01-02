"""Verify Bit Calc expression and whole-pane clipboard exports."""

import unittest
from unittest.mock import Mock

from application.app import Application
from terminal_kernel.types import Click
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

    def test_copy_buttons_export_expression_and_full_register_snapshot(self):
        spans = self.app.tools.bitcalc.row_at(9, None)[0]
        rendered = "".join(span.text for span in spans)
        self.assertIn("Expression:    [Copy] [Copy All]", rendered)

        self.click("bitcalc_copy_expression")
        self.click("bitcalc_copy_all")

        calls = self.app.terminal.copy_to_clipboard.call_args_list
        self.assertEqual(calls[0].args[0], "a = b;\n r = a;")
        copied = calls[1].args[0]
        self.assertIn("a: 0b00000000'00000000'00000000'00000000'00000000'00000000'00000000'00000011 (=3)", copied)
        self.assertIn("\n\na = b;", copied)
        self.assertNotIn("[X]", copied)
        self.assertNotIn("Expression:", copied)
        self.assertEqual(register_value(self.app.tools.bitcalc.state.registers[0]), 3)
        self.assertEqual(copied, self.app.tools.bitcalc.state.copy_all_text())


if __name__ == "__main__":
    unittest.main()
