"""Exercise Bit Calc memory, rendering, tool routing and actual C++ execution."""

import unittest
from concurrent.futures import Future
from pathlib import Path
from shutil import which
from threading import Event
from unittest.mock import Mock

from application.app import Application
from compiler.bitcalc_run import run_bitcalc
from compiler.models import CompilerDriver, CompilerInventory, CompilerOptions, RunRequest, RunResult
from compiler.process_posix import PosixProcesses, ProcessResult
from config.settings import BITCALC_REGISTERS
from file_kernel.file_posix import PosixFiles
from terminal_kernel.types import Click, Key, Style, Wheel
from tools_display.bitcalc import BitCalcResult, BitCalcState, parse_registers, terminated_expression
from tools_display.bitcalc_view import BitCalcView, register_row

def binary_rows(values):
    return "".join(f"{name}:{value:064b}\n" for name, value in zip(BITCALC_REGISTERS, values)).encode()

def values(state):
    return [int("".join(str(int(bit)) for bit in row), 2) for row in state.registers]

class MemoryTests(unittest.TestCase):
    def test_bit_order_shifts_clear_readonly_and_reset(self):
        state = BitCalcState()
        state.expression.replace_source("a++;")
        state.edit_register(0, "bit:63")
        state.edit_register(1, "bit:0")
        self.assertEqual(values(state), [1, 1 << 63] + [0] * 7)
        state.edit_register(0, "left")
        state.edit_register(1, "left")
        self.assertEqual(values(state), [2] + [0] * 8)
        state.edit_register(0, "right")
        self.assertEqual(values(state)[0], 1)
        state.edit_register(0, "clear")
        state.edit_register(0, "bit:8")
        state.edit_register(0, "left8")
        self.assertEqual(values(state)[0], 1 << 63)
        state.edit_register(0, "right8")
        self.assertEqual(values(state)[0], 1 << 55)
        state.edit_register(0, "or7f")
        self.assertEqual(values(state)[0], (1 << 55) | 255)
        state.edit_register(7, "bit:63")
        self.assertEqual(values(state), [(1 << 55) | 255] + [0] * 6 + [1, 0])
        state.edit_register(8, "bit:63")
        self.assertEqual(values(state)[8], 0)
        state.publish(BitCalcResult(parse_registers(binary_rows(list(range(1, 10))))))
        state.edit_register(8, "clear")
        self.assertEqual(values(state)[8], 9)
        state.reset()
        self.assertEqual(values(state), [0] * 9)
        self.assertEqual(state.expression.buffer.text, "a++;")

    def test_only_code_tokens_keep_prior_register_values(self):
        state = BitCalcState()
        state.registers[8][0] = True
        state.expression.replace_source("""// r is a comment
const char* text = "a";
c = d;""")
        source = state.source()
        self.assertIn("uint64_t a = 0b" + "0" * 64 + "ULL;", source)
        self.assertIn("uint64_t d = 0b" + "0" * 64 + "ULL;", source)
        self.assertIn("uint64_t e = 0b" + "0" * 64 + "ULL;", source)
        self.assertIn("uint64_t r = 0b" + "0" * 64 + "ULL;", source)
        self.assertIn('// r is a comment', source)
        state.expression.replace_source('const char* text = "r"; /* a */ r = d;')
        source = state.source()
        self.assertIn("uint64_t r = 0b" + "1" + "0" * 63 + "ULL;", source)
        self.assertIn("uint64_t d = 0b" + "0" * 63 + "0ULL;", source)
        state.expression.replace_source('const char* text = "e"; /* f */ e = f; h = g;')
        source = state.source()
        self.assertIn("uint64_t e = 0b" + "0" * 64 + "ULL;", source)
        self.assertIn("uint64_t f = 0b" + "0" * 64 + "ULL;", source)
        self.assertIn("uint64_t g = 0b" + "0" * 64 + "ULL;", source)
        self.assertIn("uint64_t h = 0b" + "0" * 64 + "ULL;", source)

    def test_expression_terminator_ignores_trailing_spaces_and_linebreaks(self):
        self.assertEqual(terminated_expression("  b = a   \n  "), "b = a;")
        self.assertEqual(terminated_expression("b = a;  \n\n"), "b = a;")
        self.assertEqual(terminated_expression("  \n "), "")

    def test_exact_protocol_validation_and_atomic_failure(self):
        data = binary_rows(list(range(1, 10)))
        for malformed in (data[:-3], data + b"extra", data.replace(b"r:", b"z:"), data.replace(b"1", b"2")):
            with self.subTest(malformed=malformed):
                with self.assertRaises(ValueError):
                    parse_registers(malformed)
        state = BitCalcState()
        state.publish(BitCalcResult(parse_registers(data)))
        state.publish(BitCalcResult(diagnostics=("bad",)))
        self.assertEqual(values(state), list(range(1, 10)))
        self.assertEqual(state.diagnostics, ("bad",))

    def test_register_styles_and_clipping(self):
        state = BitCalcState()
        state.edit_register(0, "bit:63")
        row, hits = register_row(0, state.registers[0], True)
        text = "".join(span.text for span in row)
        self.assertEqual(
            text, "a: " + "00000000 " * 7 +
            "00000001 [X] [<<] [>>] [<<8] [>>8] [|0x7F] (=1)"
        )
        self.assertEqual([span.style for span in row if span.text == "1"], [Style.BIT_ONE])
        self.assertEqual(len([span for span in row if span.style == Style.BIT_ZERO]), 63)
        self.assertEqual(len(hits), 70)
        button_styles = [span.style for span in row if span.text.startswith("[")]
        self.assertEqual(button_styles, [Style.MENU_INACTIVE] * 6)
        _, read_only_hits = register_row(8, state.registers[8], False)
        self.assertEqual(read_only_hits, ())
        r_text = "".join(span.text for span in register_row(8, state.registers[8], False)[0])
        self.assertEqual(text.index(" (=1)"), r_text.index(" (=0)"))
        view = BitCalcView()
        view.left = 67
        rows, clipped, _ = view.render(20, 8, False)
        self.assertTrue(any(hit.action == "bitcalc_reg:0:bit:63" for hit in clipped))
        self.assertTrue(all(0 <= hit.column < 20 and hit.column + hit.width <= 20 for hit in clipped))
        self.assertTrue(all(sum(len(span.text) for span in row) == 20 for row in rows))

class CalculatorCompilerTests(unittest.TestCase):
    def test_real_compiler_copies_all_nine_values_and_clears_unreferenced(self):
        driver = which("g++") or which("clang++")
        if driver is None:
            self.skipTest("No C++ compiler")
        files, processes = PosixFiles(), PosixProcesses()
        state = BitCalcState()
        state.edit_register(0, "bit:63")
        state.expression.replace_source("b=a; c=b; d=c; e=d; f=e; g=f; h=g; r=h;")
        compiler = CompilerDriver("gcc" if "g++" in driver else "clang", None, Path(driver))
        def execute():
            request = RunRequest(state.source(), compiler, CompilerOptions())
            return run_bitcalc(request, files, processes, Event())
        state.publish(execute())
        self.assertEqual(values(state), [1] * 9, state.diagnostics)
        state.expression.replace_source("c = a ^ b; // r is only mentioned here")
        state.publish(execute())
        self.assertEqual(values(state), [1, 1, 0, 0, 0, 0, 0, 0, 0], state.diagnostics)
        state.expression.replace_source("r <<= 63; a = r;")
        state.publish(execute())
        self.assertEqual(values(state), [0] * 9, state.diagnostics)
        state.edit_register(0, "bit:0")
        state.expression.replace_source("b = a  \n\n  ")
        state.publish(execute())
        self.assertEqual(values(state), [1 << 63, 1 << 63] + [0] * 7, state.diagnostics)
        for code in ("invalid C++", "return 7;", "return 0;", 'std::cout << "unexpected";'):
            state.expression.replace_source(code)
            result = execute()
            self.assertIsNone(result.registers)
            self.assertTrue(result.diagnostics)
            state.publish(result)
            self.assertEqual(values(state), [1 << 63, 1 << 63] + [0] * 7)

    def test_build_warnings_do_not_contaminate_protocol_and_no_assembly(self):
        processes = Mock()
        processes.execute.side_effect = [
            ProcessResult(b"warning: example\n", returncode=0),
            ProcessResult(binary_rows(list(range(1, 10))), returncode=0),
        ]
        driver = CompilerDriver("gcc", None, Path("/test/g++"))
        result = run_bitcalc(RunRequest("code", driver, CompilerOptions()), PosixFiles(), processes, Event())
        self.assertEqual(result.registers, parse_registers(binary_rows(list(range(1, 10)))))
        self.assertEqual(processes.execute.call_count, 2)
        self.assertNotIn("-S", processes.execute.call_args_list[0].args[0])

class ToolsIntegrationTests(unittest.TestCase):
    def setUp(self):
        terminal = Mock()
        terminal.size.return_value = (24, 120)
        self.app = Application(terminal, Mock(), Mock())
        self.worker = Mock()
        self.app.selection.load(CompilerInventory((CompilerDriver("gcc", None, Path("/test/g++")),)))
        self.state = self.app.tools.bitcalc.state

    def event(self, event):
        page = self.app.compose_screen()
        groups = {name: row.controls for name, row in self.app.control_rows().items()}
        action = self.app.router.route(event, groups, page)
        if action:
            self.app.dispatch(action, page.layout, self.worker)

    def click(self, action):
        hit = next(hit for hit in self.app.compose_screen().hits if hit.action == action)
        self.event(Click(hit.rect.row, hit.rect.column))

    def select_calculator(self):
        self.click("tool:bitcalc")
        self.click("maximize_tools")

    def test_mode_switch_and_memory_clicks_keep_expression_and_includes(self):
        self.click("category:STL")
        self.select_calculator()
        for register_index in (4, 5, 6, 7):
            self.click(f"bitcalc_reg:{register_index}:bit:63")
            self.assertEqual(values(self.state)[register_index], 1)
        self.assertEqual(values(self.state)[8], 0)
        self.click("bitcalc_reg:0:bit:63")
        self.click("bitcalc_reg:0:left")
        self.assertEqual(values(self.state)[0], 2)
        self.click("bitcalc_reg:0:right")
        self.assertEqual(values(self.state)[0], 1)
        self.click("bitcalc_reg:0:clear")
        self.assertEqual(values(self.state)[0], 0)
        self.click("bitcalc_reg:0:bit:8")
        self.click("bitcalc_reg:0:left8")
        self.assertEqual(values(self.state)[0], 1 << 63)
        self.click("bitcalc_reg:0:right8")
        self.assertEqual(values(self.state)[0], 1 << 55)
        self.click("bitcalc_reg:0:clear")
        self.click("bitcalc_reg:0:or7f")
        self.assertEqual(values(self.state)[0], 255)
        page = self.app.compose_screen()
        hit = next(hit for hit in page.hits if hit.group == "bitcalc_expression")
        self.event(Click(hit.rect.row, hit.rect.column))
        self.event(Key("text", "r = a;"))
        self.event(Key("enter"))
        self.event(Key("text", "b = r;"))
        self.assertEqual(self.state.expression.buffer.text, "r = a;\nb = r;")
        self.event(Key("undo"))
        self.assertEqual(self.state.expression.buffer.text, "r = a;\n")
        self.event(Key("redo"))
        self.click("bitcalc_reset")
        self.assertEqual(self.state.expression.buffer.text, "r = a;\nb = r;")
        self.click("tool:includes")
        self.assertEqual(self.app.tools.includes.category, "STL")
        self.click("tool:bitcalc")
        self.assertEqual(self.state.expression.buffer.text, "r = a;\nb = r;")
        self.assertIsNone(self.app.compose_screen().frame.cursor)

    def test_expression_copy_button_sends_full_text_to_terminal(self):
        self.select_calculator()
        self.state.expression.replace_source("a = b;\n r = a;")
        self.state.registers[0][-2:] = [True, True]

        page = self.app.compose_screen()
        hits = {hit.action: hit for hit in page.hits if hit.action in (
            "bitcalc_copy_expression", "bitcalc_copy_all",
        )}
        rendered = "".join(span.text for span in self.app.tools.bitcalc.row_at(len(BITCALC_REGISTERS), None)[0])
        self.assertIn("Expression:    [Copy] [Copy All]", rendered)
        for action in ("bitcalc_copy_expression", "bitcalc_copy_all"):
            hit = hits[action]
            self.event(Click(hit.rect.row, hit.rect.column))

        self.assertEqual(self.app.terminal.copy_to_clipboard.call_args_list[0].args[0], "a = b;\n r = a;")
        copied = self.app.terminal.copy_to_clipboard.call_args_list[1].args[0]
        self.assertIn("a: 0b00000000'00000000'00000000'00000000'00000000'00000000'00000000'00000011 (=3)", copied)
        self.assertIn("\n\na = b;", copied)
        self.assertNotIn("[X]", copied)
        self.assertNotIn("Expression:", copied)
        self.assertEqual(copied, self.state.copy_all_text())

    def test_f5_lock_publication_and_source_isolation(self):
        self.select_calculator()
        self.app.publish_result(RunResult("old", "command", True, "Execution", ("asm",), ("out",)))
        previous = self.app.result
        self.state.expression.replace_source("b=a;")
        future = Future()
        self.worker.submit.return_value = future
        self.state.edit_register(0, "bit:63")
        self.event(Key("run"))
        self.assertTrue(self.state.running)
        self.assertTrue(all(not control.enabled for control in self.app.control_rows()["tools_controls"].controls))
        page = self.app.compose_screen()
        self.assertFalse(any(hit.action and hit.action.startswith("bitcalc_reg:") for hit in page.hits))
        self.assertFalse(any(hit.group == "bitcalc_expression" for hit in page.hits))
        self.app.activate("bitcalc_reset", self.worker)
        self.app.activate("tool:includes", self.worker)
        self.app.activate("bitcalc_reg:0:clear", self.worker)
        self.app.router.set_focus("bitcalc_expression")
        self.event(Key("text", "x"))
        self.event(Key("run"))
        self.assertEqual(self.worker.submit.call_count, 1)
        self.assertEqual(self.app.tools.mode, "bitcalc")
        self.assertEqual(values(self.state)[0], 1)
        self.assertEqual(self.state.expression.buffer.text, "b=a;")
        future.set_result(BitCalcResult(parse_registers(binary_rows([1, 1, 0, 0, 7, 0, 0, 0, 0]))))
        self.assertTrue(self.app.collect_jobs())
        self.assertFalse(self.state.running)
        self.assertEqual(values(self.state), [1, 1, 0, 0, 7, 0, 0, 0, 0])
        self.assertIs(self.app.result, previous)
        self.assertEqual(self.app.output.lines, ("out",))

    def test_narrow_tools_keep_rows_reachable_with_scrolling(self):
        self.select_calculator()
        self.app.terminal.size.return_value = (12, 40)
        self.app.maximized_pane = None
        self.app.router.set_focus("tools")
        page = self.app.compose_screen()
        self.assertEqual(len(page.frame.rows), 12)
        for _ in range(80):
            self.event(Key("right"))
        self.assertGreater(self.app.tools.bitcalc.left, 0)
        page = self.app.compose_screen()
        self.assertTrue(any(hit.action == "bitcalc_reg:0:right" for hit in page.hits))
        self.event(Wheel(page.layout.tools.row, page.layout.tools.column, 1))
        self.assertGreater(self.app.tools.bitcalc.top, 0)
        self.event(Key("tab"))
        page = self.app.compose_screen()
        self.assertIsNotNone(page.frame.cursor)

if __name__ == "__main__":
    unittest.main()
