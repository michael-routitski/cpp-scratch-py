"""Test the include catalog, source insertion and assembly token styles."""

import unittest
from unittest.mock import Mock

from application.app import Application
from asm_display.highlight import highlight_assembly
from code_editor.buffer import Position
from code_editor.editing import Editor
from code_editor.includes import inspect_includes
from compiler.models import RunResult
from config.settings import INCLUDE_CATEGORIES, MAX_INCLUDE_DESCRIPTION, get_include_references
from terminal_kernel.types import Click, Key, Span, Style, Wheel


class IncludeEditTests(unittest.TestCase):
    def test_conditional_headers_are_recognized_and_insertion_stays_outside(self):
        source = (
            '  # include "vector"\n'
            '/*\n#include <set>\n*/\n'
            '#if ENABLE_ARRAY\n#include <array>\n'
            '#ifdef ENABLE_MAP\n#include <map>\n#endif\n#endif\n'
            'int main() {}'
        )
        editor = Editor()
        editor.replace_source(source)
        editor.buffer.caret = Position(10, 4)
        self.assertEqual(inspect_includes(source).headers, {"vector", "array", "map"})
        editor.insert_include("array")
        self.assertEqual(editor.buffer.text, source)
        editor.insert_include("set")
        expected = source.replace("#endif\nint main", "#endif\n#include <set>\nint main")
        self.assertEqual(editor.buffer.text, expected)
        self.assertEqual(editor.buffer.caret, Position(11, 4))
        editor.apply_history("undo")
        self.assertEqual((editor.buffer.text, editor.buffer.caret), (source, Position(10, 4)))

    def test_inserts_in_empty_source_and_at_end_without_a_trailing_newline(self):
        editor = Editor()
        editor.insert_include("vector")
        self.assertEqual(editor.buffer.text, "#include <vector>\n")
        editor.replace_source("#include <vector>")
        editor.insert_include("map")
        self.assertEqual(editor.buffer.text, "#include <vector>\n#include <map>")

    def test_ignores_directive_text_in_a_raw_string(self):
        source = 'auto example = R"tag(\n#include <map>\n)tag";\n#include <vector>'
        self.assertEqual(inspect_includes(source).headers, {"vector"})


class IncludePickerTests(unittest.TestCase):
    def setUp(self):
        terminal = Mock()
        terminal.size.return_value = (25, 130)
        self.app = Application(terminal, Mock(), Mock())
        self.worker = Mock()

    def dispatch(self, event):
        page = self.app.compose_screen()
        groups = {name: row.controls for name, row in self.app.control_rows().items()}
        action = self.app.router.route(event, groups, page)
        if action:
            self.app.dispatch(action, page.layout, self.worker)

    def click(self, name):
        page = self.app.compose_screen()
        hit = next(hit for hit in page.hits if hit.action == name)
        self.dispatch(Click(hit.rect.row, hit.rect.column))

    def test_catalog_filters_excludes_included_headers_and_supports_click_undo(self):
        references = get_include_references()
        self.assertEqual({entry.category for entry in references}, set(INCLUDE_CATEGORIES))
        self.assertTrue(all(len(entry.description) <= MAX_INCLUDE_DESCRIPTION for entry in references))
        self.app.compose_screen()
        self.assertFalse({"cstdint", "iostream"} & {entry.name for entry in self.app.tools.includes.entries})
        names = [entry.name for entry in self.app.tools.includes.entries]
        self.assertEqual(names, sorted(names))

        self.click("category:STL")
        self.app.compose_screen()
        self.assertTrue(all(entry.category == "STL" for entry in self.app.tools.includes.entries))
        self.click("include:algorithm")
        self.app.compose_screen()
        self.assertIn("#include <iostream>\n#include <algorithm>\n", self.app.editor.buffer.text)
        self.assertNotIn("algorithm", {entry.name for entry in self.app.tools.includes.entries})
        self.dispatch(Key("undo"))
        self.app.compose_screen()
        self.assertNotIn("#include <algorithm>", self.app.editor.buffer.text)
        self.assertIn("algorithm", {entry.name for entry in self.app.tools.includes.entries})
        self.click("category:STL")
        self.assertIsNone(self.app.tools.includes.category)

    def test_filter_toolbar_keyboard_and_mouse_wheel(self):
        for key in ("focus_right", "focus_down", "tab", "right", "right", "right", "enter", "tab"):
            self.dispatch(Key(key))
        self.assertEqual(self.app.router.focus, "tools")
        self.assertEqual(self.app.tools.includes.category, "strings")
        box = self.app.compose_screen().layout.tools
        self.dispatch(Wheel(box.row, box.column, 1))
        self.assertGreater(self.app.tools.includes.top, 0)
        name = self.app.tools.includes.selected_name()
        self.dispatch(Key("enter"))
        self.assertIn(f"#include <{name}>", self.app.editor.buffer.text)

    def test_aligned_headers_keep_the_first_text_column_on_both_sides(self):
        page = self.app.compose_screen()
        layout = page.layout
        header = "".join(span.text for span in page.frame.rows[layout.source.row - 1])
        lower = "".join(span.text for span in page.frame.rows[layout.output.row - 2])
        self.assertEqual(layout.source.width, layout.assembly.width)
        self.assertEqual(layout.output.width, layout.tools.width)
        self.assertEqual(header.index("Source"), layout.source_text.column)
        self.assertEqual(header.index("Assembly"), layout.assembly_text.column)
        self.assertEqual(lower.index("Output"), layout.source_text.column)
        self.assertEqual(lower.index("Tools"), layout.tools.column + layout.tools_gutter)
        self.assertIn("Tools [Includes*] [Bcalc] |", lower)

    def test_lower_panes_have_numbered_gutters_and_aligned_colored_include_names(self):
        self.app.output.replace(("first output", "second output"))
        page = self.app.compose_screen()
        layout = page.layout
        output_row = page.frame.rows[layout.output.row]
        include_row = page.frame.rows[layout.tools.row]
        self.assertEqual(output_row[0], Span("  1 ", Style.GUTTER_INACTIVE))
        self.assertEqual(include_row[layout.tools_gutter].style, Style.DIRECTIVE)
        self.assertEqual(layout.output_text.column, layout.output.column + layout.output_gutter)
        self.assertEqual(layout.tools_text.column, layout.tools.column + layout.tools_gutter)

        first = self.app.tools.includes.entries[0]
        second = self.app.tools.includes.entries[1]
        first_row = self.app.tools.includes.entry_spans(0, False)
        second_row = self.app.tools.includes.entry_spans(1, False)
        first_description = next(index for index, span in enumerate(first_row) if first.description in span.text)
        second_description = next(index for index, span in enumerate(second_row) if second.description in span.text)
        first_prefix = sum(len(span.text) for span in first_row[:first_description])
        second_prefix = sum(len(span.text) for span in second_row[:second_description])
        self.assertEqual(first_prefix, second_prefix)
        self.assertEqual(first_row[1].style, Style.DIRECTIVE)
        self.assertEqual(first_row[1].text, f"<{first.name}>")

        self.app.router.focus = "output"
        active = self.app.compose_screen()
        self.assertEqual(active.frame.rows[active.layout.output.row][0].style, Style.GUTTER_ACTIVE)
        self.app.router.focus = "tools"
        active = self.app.compose_screen()
        self.assertEqual(
            [span.style for span in active.frame.rows[active.layout.tools.row]
             if span.text == "  1 "][0], Style.GUTTER_ACTIVE,
        )

    def test_first_include_row_click_only_activates_then_second_click_inserts(self):
        page = self.app.compose_screen()
        hit = next(hit for hit in page.hits if hit.action and hit.action.startswith("include:"))
        self.dispatch(Click(hit.rect.row, hit.rect.column))
        name = hit.action.removeprefix("include:")
        self.assertEqual(self.app.router.focus, "tools")
        self.assertEqual(self.app.tools.includes.selected_name(), name)
        self.assertNotIn(f"#include <{name}>", self.app.editor.buffer.text)
        self.dispatch(Click(hit.rect.row, hit.rect.column))
        self.assertIn(f"#include <{name}>", self.app.editor.buffer.text)


class SourceDiagnosticTests(unittest.TestCase):
    def test_source_actions_are_colored_only_when_source_is_active(self):
        terminal = Mock()
        terminal.size.return_value = (24, 120)
        app = Application(terminal, Mock(), Mock())
        app.router.focus = "source_controls"
        row = app.compose_screen().frame.rows[0]
        self.assertIn(Span("<Run>", Style.RUN_ACTIVE), row)
        self.assertIn(Span("[Reset]", Style.RESET_ACTIVE), row)
        self.assertIn(Span("[Clear]", Style.CLEAR_ACTIVE), row)
        app.router.focus = "assembly"
        row = app.compose_screen().frame.rows[0]
        self.assertIn(Span("[Run]", Style.HEADER_INACTIVE), row)
        self.assertIn(Span("[Reset]", Style.HEADER_INACTIVE), row)
        self.assertIn(Span("[Clear]", Style.HEADER_INACTIVE), row)

    def test_build_location_highlights_error_suffix_only_for_matching_source(self):
        source = "int main() {\n  bad();\n}"
        terminal = Mock()
        terminal.size.return_value = (24, 120)
        app = Application(terminal, Mock(), Mock())
        app.editor.replace_source(source)
        app.publish_result(RunResult(source, "g++", False, "Build", output=("main.cpp:2:3: error",)))
        page = app.compose_screen()
        source_row = page.frame.rows[page.layout.source.row + 1]
        self.assertIn(Span("  ", Style.CONTENT), source_row)
        self.assertIn(Span("bad", Style.ERROR_LINE), source_row)

        app.editor.key(Key("text", "x"), page.layout.source.height)
        page = app.compose_screen()
        self.assertFalse(any(span.style == Style.ERROR_LINE for span in page.frame.rows[page.layout.source.row]))


class AssemblyHighlightTests(unittest.TestCase):
    def test_att_tokens_and_comments_keep_the_original_text(self):
        line = "\tmovl $-0x10, %eax # immediate $1 and register %rax"
        spans = highlight_assembly(line)
        self.assertEqual("".join(span.text for span in spans), line)
        self.assertIn(Span("$-0x10", Style.PARENTHESIS), spans)
        self.assertIn(Span("%eax", Style.DIRECTIVE), spans)
        self.assertIn(Span("# immediate $1 and register %rax", Style.ASM_COMMENT), spans)
        self.assertEqual(highlight_assembly("main:"), (Span("main:", Style.BRACE),))
        self.assertTrue(all(span.style == Style.CONTENT for span in highlight_assembly('.string "# $1 %eax"')))


if __name__ == "__main__":
    unittest.main()
