"""Verify decimal register editing and its TUI focus behavior."""

import unittest
from unittest.mock import Mock

from application.app import Application
from config.settings import Style
from terminal_kernel.types import Click, Key
from tools_display.bitcalc import BitCalcState, register_value
from tools_display.bitcalc_view import register_row


class DecimalRegisterStateTests(unittest.TestCase):
    def test_decimal_label_is_dim_and_value_uses_bit_tones(self):
        state = BitCalcState()
        state.begin_decimal_edit(4)
        row, _ = register_row(4, state.registers[4], True, state.decimal_edit)
        spans = {span.text: span.style for span in row}
        self.assertEqual(spans[" dec:"], Style.MENU_INACTIVE)
        self.assertEqual(spans["0"], Style.BIT_ZERO_SELECTED)

        state.decimal_key(Key("text", "5"))
        row, _ = register_row(4, state.registers[4], True, state.decimal_edit)
        decimal_span = next(span for span in row if span.text == "5")
        self.assertEqual(decimal_span.style, Style.BIT_ONE)

        state.finish_decimal_edit()
        state.begin_decimal_edit(4)
        row, _ = register_row(4, state.registers[4], True, state.decimal_edit)
        decimal_span = next(span for span in row if span.text == "5")
        self.assertEqual(decimal_span.style, Style.BIT_ONE_SELECTED)

    def test_valid_edits_update_bits_and_accept_unsigned_max(self):
        state = BitCalcState()
        self.assertTrue(state.begin_decimal_edit(4))
        state.decimal_key(Key("text", "42"))
        self.assertEqual(register_value(state.registers[4]), 42)
        self.assertTrue(state.finish_decimal_edit())

        self.assertTrue(state.begin_decimal_edit(5))
        state.decimal_key(Key("text", "18446744073709551615"))
        self.assertEqual(register_value(state.registers[5]), (1 << 64) - 1)
        self.assertTrue(state.finish_decimal_edit())

    def test_overflow_keeps_last_valid_bits_and_escape_restores_original(self):
        state = BitCalcState()
        state.begin_decimal_edit(4)
        state.decimal_key(Key("text", "42"))
        state.finish_decimal_edit()
        state.begin_decimal_edit(4)
        state.decimal_key(Key("text", "18446744073709551616"))
        self.assertTrue(state.decimal_edit.invalid)
        self.assertEqual(register_value(state.registers[4]), 42)
        self.assertFalse(state.finish_decimal_edit())

        state.decimal_key(Key("escape"))
        self.assertEqual(register_value(state.registers[4]), 42)
        self.assertIsNone(state.decimal_edit)
        self.assertFalse(state.begin_decimal_edit(8))


class DecimalRegisterUiTests(unittest.TestCase):
    def setUp(self):
        self.terminal = Mock()
        self.terminal.size.return_value = (24, 120)
        self.app = Application(self.terminal, Mock(), Mock())
        self.app.tools.switch("bitcalc")
        self.app.maximized_pane = "tools"
        self.worker = Mock()

    def event(self, event):
        page = self.app.compose_screen()
        groups = {name: row.controls for name, row in self.app.control_rows().items()}
        action = self.app.router.route(event, groups, page)
        if action is not None:
            self.app.dispatch(action, page.layout, self.worker)

    def test_click_edits_live_and_enter_accepts(self):
        page = self.app.compose_screen()
        hit = next(hit for hit in page.hits if hit.action == "bitcalc_decimal:4")
        self.event(Click(hit.rect.row, hit.rect.column))
        self.event(Key("text", "123"))

        self.assertEqual(register_value(self.app.tools.bitcalc.state.registers[4]), 123)
        row = "".join(span.text for span in self.app.tools.bitcalc.row_at(4, None)[0])
        self.assertIn("dec:123", row)
        self.event(Key("enter"))
        self.assertIsNone(self.app.tools.bitcalc.state.decimal_edit)
        self.assertEqual(self.app.router.focus, "tools")

    def test_invalid_value_blocks_run_until_cancelled(self):
        page = self.app.compose_screen()
        hit = next(hit for hit in page.hits if hit.action == "bitcalc_decimal:4")
        self.event(Click(hit.rect.row, hit.rect.column))
        self.event(Key("text", "18446744073709551616"))
        self.event(Key("run"))

        self.assertTrue(self.app.tools.bitcalc.state.decimal_edit.invalid)
        self.assertEqual(self.worker.submit.call_count, 0)
        self.assertEqual(self.app.router.focus, "bitcalc_decimal")
        self.event(Key("escape"))
        self.assertIsNone(self.app.tools.bitcalc.state.decimal_edit)


if __name__ == "__main__":
    unittest.main()
