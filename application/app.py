"""Coordinate terminal input, background compiler jobs, pane state, and export."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from threading import Event
from asm_display.buffer import AssemblyBuffer
from code_editor.editing import Editor
from code_editor.view import source_controls
from compiler.discovery import discover_compilers
from compiler.models import CompilerInventory, RunRequest, RunResult
from compiler.options import CompilerSelection
from compiler.run import run_source
from application.control_rows import ControlRow
from application.clipboard import Clipboard
from export.view import ExportView
from application.input_router import InputRouter
from tools_display.view import ToolsView
from tools_display.bitcalc import BitCalcResult
from compiler.bitcalc_run import run_bitcalc
from application.actions import ApplicationActions
from mirror.view import MirrorView
from options_display.view import OptionsView
from result_display.buffer import ResultBuffer
from application.screen import FrameComposer
from application.layout import PaneSizing, minimum_split_widths
from persistence.state import LayoutState, Persistence
from terminal_kernel.types import Key
class Application(ApplicationActions):
    def __init__(self, terminal, files, processes, state_dir: Path | None = None):
        self.terminal = terminal
        self.clipboard = Clipboard(terminal)
        self.files = files
        self.processes = processes
        self.cwd = files.current_directory(); self.application_path = str(Path(__file__).resolve().parents[1])
        self.persistence = Persistence(
            files, state_dir if state_dir is not None else Path(__file__).resolve().parents[1],
        )
        self.editor = Editor.new_scratchpad()
        saved_source = self.persistence.load_source()
        if saved_source is not None:
            self.editor.replace_external(saved_source)
        self.selection = CompilerSelection()
        self.options_view = OptionsView()
        self.assembly = AssemblyBuffer()
        self.output = ResultBuffer()
        self.tools = ToolsView()
        self.export = ExportView()
        self.mirror = MirrorView()
        self.router = InputRouter()
        self.pane_sizing = PaneSizing()
        saved_layout = self.persistence.load_layout()
        if saved_layout is not None: self.pane_sizing.load_percentages(saved_layout.horizontal_percent, saved_layout.vertical_percent)
        self.composer = FrameComposer()
        self.cancel = Event()
        self.result = None
        self.run_job = None
        self.run_request = None
        self.inventory_job = None
        self.mirror_run_pending = False; self.maximized_pane = None; self.footer_mode = "options"
    def run(self) -> None:
        with ThreadPoolExecutor(max_workers=1, thread_name_prefix="cpp-scratch") as worker:
            self.inventory_job = worker.submit(
                discover_compilers, self.files, self.processes, self.cwd, self.cancel,
            )
            try:
                self.event_loop(worker)
            finally:
                self.cancel.set()
    def event_loop(self, worker) -> None:
        page = None
        dirty = True
        while True:
            jobs_changed = self.collect_jobs()
            mirror_changed = self.mirror.poll(self.files, self.editor)
            if mirror_changed:
                self.composer.editor_view.resume_caret_tracking()
                if not self.mirror.feedback:
                    self.mirror_run_pending = True
            self.start_pending_mirror_run(worker)
            if dirty or jobs_changed or mirror_changed:
                page = self.compose_screen()
                self.terminal.present(page.frame)
                dirty = False
            event = self.terminal.poll()
            if event is None:
                continue
            dirty = True
            if isinstance(event, Key) and event.name != "resize":
                self.export.feedback = ""
                self.mirror.feedback = "" if not self.mirror.connected else self.mirror.feedback
            groups = {name: row.controls for name, row in self.control_rows().items()}
            action = self.router.route(event, groups, page)
            if action is None:
                continue
            if action.name == "quit":
                return
            self.dispatch(action, page.layout, worker)
    def control_rows(self):
        compiler = self.options_view.rows(self.selection)
        can_run = self.inventory_job is None and self.run_job is None
        editable = not self.mirror.connected
        return {
            "compiler": compiler,
            "source_controls": ControlRow(
                "Source ", source_controls(
                    self.editor, can_run, editable=editable, can_paste=self.clipboard.can_paste,
                ),
            ),
            "tools_controls": self.tools.controls(can_run),
            "mirror": self.mirror.header(self.router.focus in ("mirror", "mirror_path")),
            "save": self.export.header(),
        }
    def compose_screen(self):
        height, width = self.terminal.size()
        self.tools.includes.refresh(self.editor)
        return self.composer.compose(
            height, width, self.editor, self.assembly, self.output, self.tools, self.export, self.mirror,
            self.control_rows(), self.router, self.run_job is not None and not self.tools.bitcalc.state.running,
            sizing=self.pane_sizing, maximized=self.maximized_pane, footer_mode=self.footer_mode, application_path=self.application_path,
        )
    def collect_jobs(self) -> bool:
        changed = False
        if self.inventory_job is not None and self.inventory_job.done():
            try:
                inventory = self.inventory_job.result()
            except OSError as error:
                inventory = CompilerInventory((), (str(error),))
            self.selection.load(inventory)
            self.inventory_job = None
            changed = True
        if self.run_job is not None and self.run_job.done():
            if self.tools.bitcalc.state.running:
                try:
                    result = self.run_job.result()
                except Exception as error:
                    result = BitCalcResult(diagnostics=(f"Calculator: {error}",))
                self.tools.bitcalc.publish(result, self.tools.bitcalc.last_height)
            else:
                try:
                    result = self.run_job.result()
                except OSError as error:
                    result = RunResult(self.run_request.source, "", False, "Run", output=(str(error),))
                self.publish_result(result)
            self.run_job = self.run_request = None
            changed = True
        return changed
    def publish_result(self, result: RunResult) -> None:
        result = replace(result, assembly=self.assembly.annotate(result.assembly))
        self.result = result
        self.assembly.replace(result.assembly)
        self.output.update(result)
    def start_run(self, worker) -> None:
        self.persistence.save_source(self.editor.buffer.text)
        if self.inventory_job is not None or self.run_job is not None:
            return
        source = self.editor.buffer.text
        if self.selection.selected is None:
            diagnostics = self.selection.inventory.diagnostics
            message = "No usable GCC or Clang C++ driver found on PATH."
            self.publish_result(RunResult(source, "", False, "Discovery", output=(message, *diagnostics)))
            return
        self.run_request = RunRequest(source, self.selection.selected, self.selection.options)
        self.run_job = worker.submit(
            run_source, self.run_request, self.files, self.processes, self.cancel,
        )
    def start_bitcalc(self, worker) -> None:
        state = self.tools.bitcalc.state
        if self.tools.mode != "bitcalc" or self.inventory_job is not None or self.run_job is not None:
            return
        if self.selection.selected is None:
            self.tools.bitcalc.publish(BitCalcResult(diagnostics=("No usable GCC or Clang C++ driver found on PATH.",)), self.tools.bitcalc.last_height)
            return
        try:
            source = state.source()
        except OSError as error:
            self.tools.bitcalc.publish(BitCalcResult(diagnostics=(f"Calculator template: {error}",)), self.tools.bitcalc.last_height)
            return
        self.run_request = RunRequest(source, self.selection.selected, self.selection.options)
        self.run_job = worker.submit(run_bitcalc, self.run_request, self.files, self.processes, self.cancel)
        state.running = True

    def start_pending_mirror_run(self, worker) -> None:
        """Start the latest mirror-triggered run once discovery and prior runs are idle."""
        if not self.mirror_run_pending or self.inventory_job is not None or self.run_job is not None:
            return
        self.mirror_run_pending = False
        self.start_run(worker)
    def resize_panes(self, action: str, layout) -> None:
        """Resize one of the two shared pane boundaries by a single terminal cell."""
        if self.maximized_pane is not None:
            return
        _, direction = action.split("_", 1)
        if direction in ("up", "down", "up_center", "down_min"):
            if self.router.focus in ("mirror", "mirror_path", "save", "directory"):
                return
            self.pane_sizing.resize_vertical(direction, layout.available_rows)
            self.save_layout(layout)
            return
        if self.router.focus in ("compiler", "options"):
            return
        minimum_left, minimum_right = minimum_split_widths(
            len(self.editor.buffer.lines), len(self.assembly.lines),
            len(self.output.lines), self.tools.line_count,
        )
        total_width = layout.source.width + layout.assembly.width
        minimum_left = max(total_width * 50 // 100, minimum_left)
        self.pane_sizing.resize_horizontal(
            direction, total_width, minimum_left, minimum_right,
        )
        self.save_layout(layout)
    def save_layout(self, layout) -> None:
        horizontal, vertical = self.pane_sizing.percentages(
            layout.available_rows, layout.source.width + layout.assembly.width,
        )
        self.persistence.save_layout(LayoutState(horizontal, vertical))
