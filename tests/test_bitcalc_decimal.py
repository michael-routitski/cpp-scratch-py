"""Verify decimal register editing and its TUI focus behavior."""

import unittest
from unittest.mock import Mock

from application.app import Application
from terminal_kernel.types import Click, Key
from tools_display.bitcalc import BitCalcState, register_value


class DecimalRegisterStateTests(unittest.TestCase):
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
