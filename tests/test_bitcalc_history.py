"""Verify complete register history snapshots and header navigation."""

import unittest
from pathlib import Path
from unittest.mock import Mock

from application.app import Application
from compiler.models import CompilerDriver, CompilerInventory
from terminal_kernel.types import Click
from tools_display.bitcalc import BitCalcResult, BitCalcState, parse_registers


def binary_rows(values):
    return "".join(f"{name}:{value:064b}\n" for name, value in zip("abcdr", values)).encode()


def register_values(state):
    return [int("".join(str(int(bit)) for bit in row), 2) for row in state.registers]


class RegisterHistoryTests(unittest.TestCase):
    def test_run_only_history_restores_complete_state_and_caps_at_eight(self):
        state = BitCalcState()
        self.assertEqual(len(state.history), 1)
        self.assertFalse(state.can_history_back)
        state.edit_register(0, "bit:0")
        self.assertEqual(len(state.history), 1)
        self.assertFalse(state.can_history_back)
        state.publish(BitCalcResult(parse_registers(binary_rows([1, 2, 3, 4, 5]))))
        self.assertTrue(state.can_history_back)
        state.history_back()
        self.assertEqual(register_values(state), [0] * 5)
        self.assertTrue(state.can_history_forward)
        state.history_forward()
        self.assertEqual(register_values(state), [1, 2, 3, 4, 5])
        state.publish(BitCalcResult(parse_registers(binary_rows([1, 2, 3, 4, 5]))))
        self.assertEqual(len(state.history), 2)
        state.history_back()
        state.publish(BitCalcResult(parse_registers(binary_rows([6, 7, 8, 9, 10]))))
        self.assertEqual(len(state.history), 2)
        self.assertFalse(state.can_history_forward)
        for value in range(11, 20):
            state.publish(BitCalcResult(parse_registers(binary_rows([value] * 5))))
        self.assertEqual(len(state.history), state.HISTORY_LIMIT)
        self.assertEqual(register_values(state), [19] * 5)
        for _ in range(8):
            state.history_back()
        self.assertEqual(register_values(state), [12] * 5)
        self.assertFalse(state.can_history_back)

    def test_history_header_buttons_browse_runs_and_manual_edits_do_not_record(self):
        terminal = Mock()
        terminal.size.return_value = (24, 120)
        app = Application(terminal, Mock(), Mock())
        app.selection.load(CompilerInventory((CompilerDriver("gcc", None, Path("/test/g++")),)))
        app.tools.switch("bitcalc")
        state = app.tools.bitcalc.state

        def click(action):
            page = app.compose_screen()
            hit = next(hit for hit in page.hits if hit.action == action)
            app.dispatch(app.router.route(Click(hit.rect.row, hit.rect.column), {}, page), page.layout, Mock())
        state.edit_register(0, "bit:0")
        app.activate("bitcalc_run", Mock())
        self.assertEqual(len(state.history), 1)  # mocked worker has not completed
        # Publish a successful changed run just as the application does after its worker finishes.
        state.publish(BitCalcResult(parse_registers(binary_rows([1, 2, 3, 4, 5]))))
        self.assertEqual(len(state.history), 2)
        click("bitcalc_history_back")
        self.assertEqual(register_values(state), [0] * 5)
        click("bitcalc_history_forward")
        self.assertEqual(register_values(state), [1, 2, 3, 4, 5])
        click("bitcalc_reset")
        self.assertEqual(register_values(state), [0] * 5)
        self.assertEqual(len(state.history), 2)
        controls = {control.action: control for control in app.control_rows()["tools_controls"].controls}
        self.assertTrue(controls["bitcalc_history_back"].enabled)
        self.assertFalse(controls["bitcalc_history_forward"].enabled)

