"""Verify syntax highlighting of assembly instructions and function structure."""

import unittest

from asm_display.buffer import AssemblyBuffer
from asm_display.highlight import find_function_names, highlight_assembly
from terminal_kernel.types import Span, Style


class AssemblyColorTests(unittest.TestCase):
    def test_instruction_and_existing_operand_styles_are_preserved(self):
        for mnemonic in ("movl", "negb", "movq", "shrq", "shlq", "testb", "cmovnsq", "retq", "vzeroupper"):
            with self.subTest(mnemonic=mnemonic):
                line = f"\t{mnemonic} %rax, $1 # explanation"
                spans = highlight_assembly(line)
                self.assertEqual("".join(span.text for span in spans), line)
                self.assertIn(Span(mnemonic, Style.TYPE), spans)
                self.assertIn(Span("%rax", Style.DIRECTIVE), spans)
                self.assertIn(Span("$1", Style.PARENTHESIS), spans)
                self.assertIn(Span("# explanation", Style.ASM_COMMENT), spans)

    def test_function_inventory_and_structural_markers(self):
        name = "_ZN5bitl29bit_utils9shift_u64Ema"
        lines = (f"\t.globl\t{name} # Begin function", f"\t.type\t{name},@function",
                 f"{name}:", "\t.cfi_startproc", "\tretq", ".Lfunc_end0:",
                 "\t.cfi_endproc", "\t.type data,@object", "\t.globl data", "data:",
                 "\t.type main, %function", "main:", ".LFE1:")
        names = find_function_names(lines)
        self.assertEqual(names, frozenset((name, "main")))
        for line, expected in ((lines[0], name), (lines[1], name), (lines[2], name + ":"),
                               (lines[3], ".cfi_startproc"), (lines[5], ".Lfunc_end0:"),
                               (lines[6], ".cfi_endproc"), (lines[11], "main:"), (lines[12], ".LFE1:")):
            with self.subTest(line=line):
                self.assertIn(Span(expected, Style.BRACE), highlight_assembly(line, names))
        for line in lines[7:10]:
            self.assertNotIn(Style.BRACE, {span.style for span in highlight_assembly(line, names)})

    def test_replace_rebuilds_inventory_and_highlights_forward_declarations(self):
        buffer = AssemblyBuffer()
        buffer.replace((".globl example", ".type example, @function", "example:", "retq"))
        self.assertIn(Span("example", Style.BRACE), buffer.line_spans(buffer.lines[0]))
        buffer.replace((".globl example", ".type example, @object", "example:"))
        self.assertNotIn(Style.BRACE, {span.style for span in buffer.line_spans(buffer.lines[0])})

    def test_each_function_is_highlighted_once_in_full_buffer_order(self):
        lines = (".globl example", ".globl example", ".type example, @function", "example:",
                 ".cfi_startproc", "retq", ".cfi_endproc", ".globl main", ".type main, @function", "main:")
        buffer = AssemblyBuffer()
        buffer.replace(lines)
        for index, line in enumerate(lines):
            spans = buffer.line_spans_at(index)
            with self.subTest(line=index):
                self.assertEqual("".join(span.text for span in spans), line)
                if index in (0, 4, 6, 7):
                    self.assertIn(Style.BRACE, {span.style for span in spans})
                else:
                    self.assertNotIn(Style.BRACE, {span.style for span in spans})
        buffer.top = 1
        rows = buffer.rows(50, 3)
        self.assertNotIn(Style.BRACE, {span.style for row in rows for span in row})

    def test_main_without_type_and_private_function_start_at_first_definition(self):
        buffer = AssemblyBuffer()
        buffer.replace((".type private, @function", "private:", "main:", "main:"))
        self.assertIn(Style.BRACE, {span.style for span in buffer.line_spans_at(0)})
        self.assertNotIn(Style.BRACE, {span.style for span in buffer.line_spans_at(1)})
        self.assertIn(Style.BRACE, {span.style for span in buffer.line_spans_at(2)})
        self.assertNotIn(Style.BRACE, {span.style for span in buffer.line_spans_at(3)})


if __name__ == "__main__":
    unittest.main()
