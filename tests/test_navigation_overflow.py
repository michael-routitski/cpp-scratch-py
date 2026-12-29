"""Verify spatial focus and viewport edges for the terminal interface."""

import unittest
from unittest.mock import Mock

from application.app import Application
from compiler.models import CompilerDriver, CompilerInventory
from config.settings import APPEARANCES, OVERFLOW_DIM_SOFT, OVERFLOW_DIM_STRONG, Style
from pathlib import Path
from terminal_kernel.types import Key, Span
from application.viewport import fade_overflow


class NavigationTests(unittest.TestCase):
    def make_application(self):
        terminal = Mock()
        terminal.size.return_value = (16, 120)
        return Application(terminal, Mock(), Mock())

    def move(self, app, direction):
        groups = {name: row.controls for name, row in app.control_rows().items()}
        return app.router.route(Key(f"focus_{direction}"), groups, app.compose_screen())

    def test_arrows_follow_pane_geometry_and_restore_last_lower_pane(self):
        app = self.make_application()
        for direction, pane in (
            ("right", "assembly"), ("right", "assembly"), ("left", "source"),
            ("right", "assembly"), ("down", "includes"), ("down", "directory"),
            ("down", "directory"), ("up", "includes"), ("up", "assembly"),
            ("left", "source"), ("down", "output"), ("right", "includes"), ("left", "output"), ("up", "source"),
        ):
            with self.subTest(direction=direction, pane=pane):
                self.move(app, direction)
                self.assertEqual(app.router.focus, pane)

    def test_compiler_controls_are_reachable_and_unavailable_rows_are_skipped(self):
        app = self.make_application()
        self.move(app, "up")
        self.assertEqual(app.router.focus, "source_controls")
        self.move(app, "up")
        self.assertEqual(app.router.focus, "source_controls")

        gcc = CompilerDriver("gcc", "14", Path("/usr/bin/g++"))
        app.selection.load(CompilerInventory((gcc,)))
        self.move(app, "up")
        self.assertEqual(app.router.focus, "compiler")
        self.move(app, "up")
        self.assertEqual(app.router.focus, "compiler")
        self.move(app, "down")
        self.move(app, "down")
        self.assertEqual(app.router.focus, "source")


class OverflowTests(unittest.TestCase):
    def test_fade_applies_only_to_hidden_edges_and_preserves_visible_text(self):
        rows = tuple((Span(str(row), Style.DIRECTIVE),) for row in range(4))
        self.assertEqual(fade_overflow(rows, 0, 4), rows)
        self.assertEqual(
            fade_overflow(rows, 0, 9),
            (*rows[:2], (Span("2", Style.DIRECTIVE, OVERFLOW_DIM_SOFT),),
             (Span("3", Style.DIRECTIVE, OVERFLOW_DIM_STRONG),)),
        )
        self.assertEqual(
            fade_overflow(rows, 5, 9),
            ((Span("0", Style.DIRECTIVE, OVERFLOW_DIM_STRONG),),
             (Span("1", Style.DIRECTIVE, OVERFLOW_DIM_SOFT),), *rows[2:]),
        )

    def test_stronger_fade_wins_when_two_edges_overlap(self):
        rows = tuple((Span(str(row)),) for row in range(2))
        self.assertEqual(
            fade_overflow(rows, 1, 4),
            ((Span("0", Style.NORMAL, OVERFLOW_DIM_STRONG),),
             (Span("1", Style.NORMAL, OVERFLOW_DIM_STRONG),)),
        )

    def test_inactive_header_uses_disabled_foreground_and_its_own_background(self):
        inactive = APPEARANCES[Style.HEADER_INACTIVE]
        disabled = APPEARANCES[Style.HEADER_DISABLED_ACTIVE]
        self.assertEqual(inactive.foreground, disabled.foreground)
        self.assertNotEqual(inactive.background, disabled.background)
        self.assertFalse(inactive.bold)


if __name__ == "__main__":
    unittest.main()
