"""Verify discovery, build failures, process limits and atomic Markdown export."""

import shlex
import sys
import unittest
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event

from compiler.discovery import discover_compilers, parse_banner
from compiler.models import CompilerOptions, RunRequest, RunResult
from compiler.options import CompilerSelection
from compiler.process_posix import PosixProcesses, ProcessResult
from compiler.run import run_source
from export.markdown import ExportSnapshot
from export.save import save_cpp, save_snapshot
from file_kernel.file_posix import PosixFiles
from result_display.buffer import status_strip
from result_display.buffer import ResultBuffer
from config.settings import Style


class SimulatedFiles:
    def executable_candidates(self, pattern):
        for name, target in (
            ("g++", "gcc-target"), ("clang++-18", "clang-18-target"),
            ("clang++-19", "clang-target"), ("clang++", "clang-target"),
        ):
            assert pattern.fullmatch(name)
            yield Path("/test/bin") / name, Path("/test/lib") / target


class SimulatedProcesses:
    def execute(self, argv, cwd, timeout, limit, cancel):
        banners = {
            "g++": b"g++ (Test distribution 8.7.6) 14.2.0",
            "clang++-19": b"clang version 19.1.0",
            "clang++": b"clang version 19.1.0\nTarget: x86_64",
            "clang++-18": b"clang version 18.2.0",
        }
        return ProcessResult(banners[Path(argv[0]).name])


class CompilerTests(unittest.TestCase):
    def test_inventory_deduplicates_and_preserves_cpp_driver_alias(self):
        inventory = discover_compilers(SimulatedFiles(), SimulatedProcesses(), Path("/test"), Event())
        self.assertEqual(
            [(driver.path.name, driver.version) for driver in inventory.drivers],
            [("g++", "14.2.0"), ("clang++", "19.1.0"), ("clang++-18", "18.2.0")],
        )
        self.assertIsNone(parse_banner(Path("g++"), b"g++ (Distribution 8.7.6)").version)
        selection = CompilerSelection()
        selection.load(inventory)
        self.assertEqual(selection.selected.path.name, "clang++")
        self.assertEqual(selection.options.flags(), ("-O0", "-g"))
        selection.change_option("-g")
        selection.change_option("-O3")
        selection.select("/test/bin/g++")
        self.assertEqual(selection.options.flags(), ("-O0", "-g"))
        selection.select("/test/bin/clang++-18")
        self.assertEqual(selection.options.flags(), ("-O3",))

    def test_gcc_run_records_command_and_retains_assembly_on_runtime_failure(self):
        files, processes, cancel = PosixFiles(), PosixProcesses(), Event()
        inventory = discover_compilers(files, processes, files.current_directory(), cancel)
        gcc = next((driver for driver in inventory.drivers if driver.family == "gcc"), None)
        if gcc is None:
            self.skipTest("GCC is unavailable")
        request = RunRequest("int main() { return 7; }", gcc, CompilerOptions("-O2", True))
        result = run_source(request, files, processes, cancel)
        self.assertEqual((result.success, result.stage), (False, "Execution"))
        self.assertIn("exited with status 7", "\n".join(result.output))
        self.assertTrue(result.assembly)
        command = shlex.split(result.command)
        self.assertEqual(command[:4], [str(gcc.path), "-std=c++17", "-O2", "-g"])
        self.assertFalse(Path(command[-1]).parent.exists())
        broken = run_source(RunRequest("invalid C++;", gcc, request.options), files, processes, cancel)
        self.assertEqual((broken.success, broken.stage, broken.assembly), (False, "Build", ()))
        self.assertIn("error", "\n".join(broken.output).lower())

    def test_capture_is_bounded_and_timeout_reaps_the_process(self):
        processes = PosixProcesses()
        result = processes.execute(
            (sys.executable, "-c", "print('a' * 100_000)"), Path.cwd(), 2, 128, Event(),
        )
        self.assertEqual(len(result.output), 128)
        self.assertTrue(result.truncated)
        self.assertFalse(result.error)
        result = processes.execute(
            (sys.executable, "-c", "import time; time.sleep(5)"), Path.cwd(), 0.1, 128, Event(),
        )
        self.assertIn("timed out", result.error)


class ExportTests(unittest.TestCase):
    def test_export_uses_literal_paths_and_no_overwrite(self):
        with TemporaryDirectory() as directory:
            base = Path(directory)
            (base / "with spaces").mkdir()
            result = RunResult("old source", "g++ -O2 'a b.cpp'", False, "Build", output=("line`", ""))
            snapshot = ExportSnapshot("line with ```\n\n", result)
            time = datetime(2026, 12, 27, 14, 35, 7)
            saved = save_snapshot(snapshot, "with spaces", base, time, PosixFiles())
            self.assertEqual(saved.path, base / "with spaces" / "cpp-scratch_261227-143507.md")
            original = saved.path.read_text()
            self.assertIn("Source has changed since the displayed run.", original)
            self.assertIn("## Error", original)
            self.assertIn("````cpp\nline with ```\n\n````", original)
            self.assertIn(result.command, original)
            collision = save_snapshot(ExportSnapshot("different", None), "with spaces", base, time, PosixFiles())
            self.assertIsNone(collision.path)
            self.assertEqual(saved.path.read_text(), original)
            self.assertEqual(list(saved.path.parent.iterdir()), [saved.path])

    def test_export_accepts_exact_paths_and_save_cpp_writes_only_source(self):
        with TemporaryDirectory() as directory:
            base = Path(directory)
            exact_md = base / "chosen.md"
            exact_cpp = base / "chosen.cpp"
            started = datetime(2026, 12, 27, 14, 35, 7)
            md = save_snapshot(ExportSnapshot("source", None), "  chosen.md  ", base, started, PosixFiles())
            cpp = save_cpp("int main() {}\n", " chosen.cpp ", base, started, PosixFiles())
            self.assertEqual(md.path, exact_md)
            self.assertEqual(cpp.path, exact_cpp)
            self.assertEqual(exact_cpp.read_text(), "int main() {}\n")

    def test_cpp_directory_export_generates_cpp_filename(self):
        with TemporaryDirectory() as directory:
            base = Path(directory)
            started = datetime(2026, 12, 27, 14, 35, 7)
            saved = save_cpp("source", ".", base, started, PosixFiles())
            self.assertEqual(saved.path, base / "cpp-scratch_261227-143507.cpp")


class OutputStatusTests(unittest.TestCase):
    def test_status_strip_classifies_success_warning_build_and_runtime_failure(self):
        success = RunResult("", "", True, "Execution")
        warning = RunResult("", "", True, "Execution", output=("warning: unused",))
        build = RunResult("", "", False, "Build", exit_code=1)
        runtime = RunResult("", "", False, "Execution", exit_code=7, program_executed=True)
        self.assertEqual(status_strip(success), ("SUCCESS", Style.STATUS_SUCCESS))
        self.assertEqual(status_strip(warning), ("BUILD WARNINGS", Style.STATUS_WARNING))
        self.assertEqual(status_strip(build), ("BUILD FAILED", Style.STATUS_ERROR))
        self.assertEqual(status_strip(runtime), ("ERROR (code 7)", Style.STATUS_ERROR))

    def test_status_row_fills_the_entire_output_width(self):
        buffer = ResultBuffer()
        buffer.update(RunResult("", "", False, "Execution", exit_code=3, program_executed=True))
        row = buffer.status(24, margin=3)
        self.assertEqual(sum(len(span.text) for span in row), 24)
        self.assertEqual(row[0].style, Style.GUTTER_INACTIVE)
        self.assertTrue(all(span.style == Style.STATUS_ERROR for span in row[1:]))


if __name__ == "__main__":
    unittest.main()
