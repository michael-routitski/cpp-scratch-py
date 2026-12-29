"""Verify transient pane maximization and Escape restoration."""

import unittest
from unittest.mock import Mock

from application.app import Application
from application.input_router import Action
from terminal_kernel.types import Click, Key


class MaximizeTests(unittest.TestCase):
    def make_application(self):
        terminal = Mock()
        terminal.size.return_value = (24, 120)
        return Application(terminal, Mock(), Mock())

    def test_each_main_pane_has_a_toggle_and_hides_global_chrome(self):
        app = self.make_application()
        for pane in ("source", "assembly", "output", "includes"):
            with self.subTest(pane=pane):
                page = app.compose_screen()
                hit = next(hit for hit in page.hits if hit.action == f"maximize_{pane}")
                action = app.router.route(Click(hit.rect.row, hit.rect.column), {}, page)
                app.dispatch(action, page.layout, Mock())
                maximized = app.compose_screen()
                self.assertEqual(maximized.maximized, pane)
                self.assertEqual(len(maximized.frame.rows), 24)
                self.assertIn("[X]", "".join(span.text for span in maximized.frame.rows[0]))
                text = "\n".join("".join(span.text for span in row) for row in maximized.frame.rows)
                self.assertNotIn("Compiler:", text)
                self.assertNotIn("F5 Run |", text)
                app.dispatch(Action("restore_maximize"), maximized.layout, Mock())
                self.assertIsNone(app.maximized_pane)

    def test_escape_restores_maximized_pane_without_changing_layout(self):
        app = self.make_application()
        normal = app.compose_screen()
        app.maximized_pane = "source"
        maximized = app.compose_screen()
        self.assertEqual(app.router.route(Key("escape"), {}, maximized).name, "restore_maximize")
        app.dispatch(app.router.route(Key("escape"), {}, maximized), maximized.layout, Mock())
        restored = app.compose_screen()
        self.assertEqual((restored.layout.source.width, restored.layout.source.height),
                         (normal.layout.source.width, normal.layout.source.height))

if __name__ == "__main__":
    unittest.main()
