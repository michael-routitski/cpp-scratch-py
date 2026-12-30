"""Verify catalog-driven assembly annotation and exported run results."""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from application.app import Application
from asm_display.postprocess import annotate_assembly, load_instruction_comments
from compiler.models import RunResult
from compiler.models import CompilerDriver, CompilerOptions, RunRequest
from compiler.process_posix import PosixProcesses
from compiler.run import run_source
from config.settings import ASM_COMMENT_MAX_LENGTH, ASM_COMMENT_MIN_LENGTH
from export.markdown import ExportSnapshot, format_markdown
from file_kernel.file_posix import PosixFiles
from threading import Event


class AssemblyCommentTests(unittest.TestCase):
    def test_catalog_and_compiler_sample(self):
        comments = load_instruction_comments()
        self.assertGreaterEqual(len(comments), 100)
        self.assertTrue(all(ASM_COMMENT_MIN_LENGTH <= len(value) <= ASM_COMMENT_MAX_LENGTH
                            for value in comments.values()))
        source = ("\t.text", "main:", "# block", "\tmovl\t%esi, %ecx", "\tnegb\t%cl",
                  "\tmovq\t%rdi, %rax", "\tshrq\t%cl, %rax", "\tshlq\t%cl, %rdi",
                  "\ttestb\t%sil, %sil", "\tcmovnsq\t%rdi, %rax", "\tretq", "")
        result = annotate_assembly(source, comments)
        self.assertEqual(result[:3], source[:3])
        self.assertEqual(result[-1], "")
        for before, after in zip(source[3:-1], result[3:-1]):
            self.assertTrue(after.startswith(before))
            self.assertIn("# ", after)

    def test_existing_comments_unknown_lines_and_quoted_hash(self):
        comments = load_instruction_comments()
        lines = (" movl %eax, %ebx # original", " .string \"# movl\"", " movl_label:",
                 " unknown %rax", ' movq "#literal", %rax')
        output = annotate_assembly(lines, comments)
        self.assertIn("# original | ", output[0])
        self.assertEqual(output[1:4], lines[1:4])
        self.assertIn('"#literal", %rax', output[4])
        self.assertIn("# Copy", output[4])

    def test_missing_or_invalid_catalog_leaves_assembly_unchanged(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "catalog.csv"
            self.assertEqual(load_instruction_comments(path), {})
            path.write_text("instruction,comment\nmovl,too short\n", encoding="utf-8")
            self.assertEqual(load_instruction_comments(path), {})
            self.assertEqual(annotate_assembly(("movl %eax, %ebx",), {}), ("movl %eax, %ebx",))

    def test_published_assembly_and_markdown_share_annotations(self):
        terminal = Mock()
        terminal.size.return_value = (24, 120)
        app = Application(terminal, Mock(), Mock())
        raw = RunResult("int main() {}", "clang++", True, "Execution", assembly=("\tretq", ""))
        app.publish_result(raw)
        self.assertEqual(raw.assembly, ("\tretq", ""))
        self.assertEqual(app.assembly.lines[0], app.result.assembly[0])
        self.assertIn("Return control", format_markdown(ExportSnapshot(raw.source, app.result)))

    def test_real_compiler_assembly_is_annotated_when_available(self):
        if not any(shutil.which(name) for name in ("g++", "clang++")):
            self.skipTest("Neither GCC nor Clang is available")
        for executable, family in (("g++", "gcc"), ("clang++", "clang")):
            path = shutil.which(executable)
            if not path:
                continue
            with self.subTest(compiler=executable):
                driver = CompilerDriver(family, None, Path(path))
                request = RunRequest("int main() { return 0; }", driver, CompilerOptions("-O0", False))
                result = run_source(request, PosixFiles(), PosixProcesses(), Event())
                self.assertTrue(result.success, result.output)
                annotated = annotate_assembly(result.assembly, load_instruction_comments())
                self.assertTrue(any("# Return control" in line for line in annotated))

    def test_installer_copies_catalog_with_executable_launcher(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            env = dict(os.environ, HOME=directory)
            subprocess.run([str(root / "install.sh")], env=env, check=True, capture_output=True)
            target = Path(directory) / ".local/bin/scratch-cpp-py/config/assembly_comments.csv"
            self.assertEqual(target.read_bytes(), (root / "config/assembly_comments.csv").read_bytes())
            self.assertTrue(os.access(Path(directory) / ".local/bin/scpp", os.X_OK))


if __name__ == "__main__":
    unittest.main()
