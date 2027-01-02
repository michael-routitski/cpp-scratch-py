"""Dispatch terminal actions to the application capabilities."""

from datetime import datetime
from export.markdown import ExportSnapshot
from export.save import save_cpp, save_snapshot
from terminal_kernel.types import Key


class ApplicationActions:
    def dispatch(self, action, layout, worker) -> None:
        name = action.name
        state = self.tools.bitcalc.state
        if state.decimal_edit is not None and name not in (
            "bitcalc_decimal", "bitcalc_decimal_finish", "bitcalc_decimal_cancel",
        ):
            if name == "activate" and action.value in ("bitcalc_run", "bitcalc_copy_all"):
                if not state.finish_decimal_edit():
                    self.router.set_focus("bitcalc_decimal")
                    return
            elif not state.finish_decimal_edit():
                state.cancel_decimal_edit()
        if name == "bitcalc_decimal":
            state.decimal_key(action.key)
            if action.key.name in ("enter", "escape") and state.decimal_edit is None:
                self.router.set_focus("tools")
        elif name == "bitcalc_decimal_finish":
            if state.finish_decimal_edit():
                self.router.set_focus(action.value)
        elif name == "bitcalc_decimal_cancel":
            state.cancel_decimal_edit()
            self.router.set_focus("tools")
        elif name == "footer_mode":
            self.footer_mode = "options" if action.value == self.footer_mode and action.value in ("help", "info") else action.value
        elif name == "restore_maximize":
            self.maximized_pane = None
        elif name == "run":
            self.mirror_run_pending = False
            self.start_run(worker)
        elif name == "activate":
            self.activate(action.value, worker)
        elif name == "select_include":
            self.tools.includes.select_name(action.value)
        elif name == "source":
            self.composer.editor_view.resume_caret_tracking()
            self.editor.key(action.key, layout.source.height, editable=not self.mirror.connected)
        elif name == "directory":
            self.handle_path_key(self.export, action.key)
        elif name == "mirror_path":
            self.handle_path_key(self.mirror, action.key)
        elif name == "bitcalc_expression":
            editor = self.tools.bitcalc.state.expression
            if not self.handle_clipboard_action(editor, action.key.name):
                self.tools.bitcalc.expression_key(action.key, layout.tools.height)
        elif name == "tools":
            if self.tools.mode == "bitcalc":
                self.tools.bitcalc.scroll(action.key.name, layout.tools_text.width, layout.tools.height)
                return
            if action.key.name == "enter" or action.key == Key("text", " "):
                header = self.tools.includes.selected_name()
                if header is not None and not self.mirror.connected:
                    self.editor.insert_include(header)
            else:
                self.tools.includes.move(action.key.name, layout.tools.height)
        elif name == "place_caret":
            self.place_caret(action, layout)
        elif name == "scroll_lines":
            self.scroll_lines(action.value, action.lines, layout)
        elif name == "resize":
            self.resize_panes(action.value, layout)
        elif name in ("assembly", "output"):
            pane, rect = (self.assembly, layout.assembly_text) if name == "assembly" else (self.output, layout.output)
            pane.scroll(action.key.name, rect.width, rect.height)
    def scroll_lines(self, pane: str, lines: int, layout) -> None:
        if pane == "source":
            self.composer.editor_view.scroll_lines(self.editor, lines, layout.source.height)
        elif pane == "assembly":
            rect = layout.assembly_text
            self.assembly.scroll_lines(lines, rect.width, rect.height)
        elif pane == "output":
            rect = layout.output
            self.output.scroll_lines(lines, rect.width, rect.height)
        elif pane == "tools":
            if self.tools.mode == "bitcalc":
                self.tools.bitcalc.scroll_lines(lines, layout.tools_text.width, layout.tools.height)
            else:
                self.tools.includes.scroll_lines(lines, layout.tools.height)

    def place_caret(self, action, layout) -> None:
        if action.value == "source":
            self.composer.editor_view.place_caret(self.editor, action.row, action.column - layout.source_gutter)
        elif action.value == "bitcalc_expression":
            self.tools.bitcalc.place_caret(action.row, action.column)
        elif action.value == "directory":
            self.export.place_caret(action.column)
        elif action.value == "mirror_path":
            self.mirror.place_caret(action.column)

    def handle_clipboard_action(self, editor, action: str) -> bool:
        if action == "copy":
            text = editor.copy_selection()
            if text is not None:
                self.clipboard.copy(text)
            return True
        if action == "cut":
            text = editor.cut_selection()
            if text is not None:
                self.clipboard.copy(text)
            return True
        if action == "paste":
            text = self.clipboard.paste()
            if text is not None:
                editor.paste_selection(text)
            return True
        return False

    def handle_path_key(self, view, key: Key) -> None:
        if key.name == "paste":
            text = self.clipboard.paste()
            if text is not None:
                view.key(Key("paste_text", text))
            return
        view.key(key)

    def activate(self, action: str, worker) -> None:
        if action.startswith("maximize_"):
            pane = action.removeprefix("maximize_")
            if pane in ("source", "assembly", "output", "tools"):
                self.maximized_pane = None if self.maximized_pane == pane else pane
                self.router.set_focus(pane)
        elif action.startswith("tool:"):
            self.tools.switch(action.removeprefix("tool:"))
        elif action == "bitcalc_run":
            self.start_bitcalc(worker)
        elif action == "bitcalc_copy_expression":
            self.clipboard.copy(self.tools.bitcalc.state.expression.buffer.text)
        elif action == "bitcalc_copy_all":
            self.clipboard.copy(self.tools.bitcalc.state.copy_all_text())
        elif action.startswith("bitcalc_decimal:"):
            self.tools.bitcalc.state.begin_decimal_edit(int(action.removeprefix("bitcalc_decimal:")))
        elif action == "bitcalc_history_back":
            self.tools.bitcalc.state.history_back()
        elif action == "bitcalc_history_forward":
            self.tools.bitcalc.state.history_forward()
        elif action == "bitcalc_reset":
            self.tools.bitcalc.state.reset()
        elif action.startswith("bitcalc_reg:"):
            _, index, operation = action.split(":", 2)
            self.tools.bitcalc.state.edit_register(int(index), operation)
        elif action.startswith("driver:"):
            self.selection.select(action.removeprefix("driver:"))
        elif action.startswith("flag:"):
            self.selection.change_option(action.removeprefix("flag:"))
        elif action.startswith("category:"):
            self.tools.includes.change_category(action.removeprefix("category:"))
        elif action.startswith("include:"):
            name = action.removeprefix("include:")
            self.tools.includes.select_name(name)
            if not self.mirror.connected:
                self.editor.insert_include(name)
        elif action in ("undo", "redo"):
            if not self.mirror.connected:
                self.editor.apply_history(action)
        elif action == "format" and not self.mirror.connected:
            self.editor.format_source()
        elif action == "reset":
            if not self.mirror.connected:
                self.editor.reset()
        elif action == "clear":
            if not self.mirror.connected:
                self.editor.clear()
        elif action == "copy":
            if not self.mirror.connected:
                self.handle_clipboard_action(self.editor, action)
        elif action == "cut":
            if not self.mirror.connected:
                self.handle_clipboard_action(self.editor, action)
        elif action == "paste":
            if not self.mirror.connected:
                self.handle_clipboard_action(self.editor, action)
        elif action == "run":
            self.mirror_run_pending = False
            self.start_run(worker)
        elif action in ("save", "export_md"):
            started = datetime.now()
            snapshot = ExportSnapshot(self.editor.buffer.text, self.result)
            result = save_snapshot(snapshot, self.export.directory, self.cwd, started, self.files)
            self.export.feedback = result.message
        elif action == "save_cpp":
            result = save_cpp(self.editor.buffer.text, self.export.directory, self.cwd, datetime.now(), self.files)
            self.export.feedback = result.message
        elif action == "connect":
            if self.mirror.connect(self.files, self.cwd, self.editor):
                self.composer.editor_view.resume_caret_tracking()
        elif action == "disconnect":
            self.mirror.disconnect()
            self.mirror_run_pending = False
            self.composer.editor_view.resume_caret_tracking()
