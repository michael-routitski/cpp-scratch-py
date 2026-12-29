"""Verify installation-local source and percentage-based pane state persistence."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from application.app import Application
from application.input_router import Action
from file_kernel.file_posix import PosixFiles
from persistence.state import LayoutState, Persistence


class PersistenceTests(unittest.TestCase):
    def test_layout_and_source_are_overwritten_in_the_two_named_files(self):
        with tempfile.TemporaryDirectory() as folder:
            persistence = Persistence(PosixFiles(), Path(folder))
            persistence.save_layout(LayoutState(0.6, 0.8))
            persistence.save_source("int main() {}\n")
            self.assertEqual(
                (Path(folder) / ".cpp-scratch-layout.txt").read_text(),
                "H_PCT=0.6\nV_PCT=0.8\n",
            )
            self.assertEqual(persistence.load_layout(), LayoutState(0.6, 0.8))
            self.assertEqual(persistence.load_source(), "int main() {}\n")
            persistence.save_source("")
            self.assertEqual((Path(folder) / ".cpp-scratch-source.cpp").read_text(), "")

    def test_application_restores_source_and_scales_loaded_layout(self):
        with tempfile.TemporaryDirectory() as folder:
            persistence = Persistence(PosixFiles(), Path(folder))
            persistence.save_layout(LayoutState(0.6, 0.8))
            persistence.save_source("persisted source")
            terminal = Mock()
            terminal.size.return_value = (24, 120)
            app = Application(terminal, PosixFiles(), Mock(), state_dir=Path(folder))
            page = app.compose_screen()
            self.assertEqual(app.editor.buffer.text, "persisted source")
            self.assertEqual(app.pane_sizing.upper_percent, 0.6)
            self.assertEqual(app.pane_sizing.left_percent, 0.8)
            self.assertEqual(page.layout.source.width, 96)

    def test_run_and_resize_overwrite_their_state_files(self):
        with tempfile.TemporaryDirectory() as folder:
            terminal = Mock()
            terminal.size.return_value = (24, 120)
            files = PosixFiles()
            app = Application(terminal, files, Mock(), state_dir=Path(folder))
            app.editor.replace_source("run source")
            app.inventory_job = Mock()
            app.start_run(Mock())
            self.assertEqual((Path(folder) / ".cpp-scratch-source.cpp").read_text(), "run source")

            page = app.compose_screen()
            app.dispatch(Action("resize", "ctrl_right"), page.layout, Mock())
            layout_state = Persistence(files, Path(folder)).load_layout()
            self.assertIsNotNone(layout_state)
            self.assertGreater(layout_state.vertical_percent, 0.5)


if __name__ == "__main__":
    unittest.main()
