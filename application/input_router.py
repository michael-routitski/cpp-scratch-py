"""Track focus and translate keyboard and mouse input into application actions."""

from dataclasses import dataclass

from config.settings import WHEEL_LINES
from terminal_kernel.types import Click, Key, Wheel

FOCUS_NEIGHBORS = {
    "compiler": {"down": "source_controls"},
    "source_controls": {"up": "compiler", "down": "source", "right": "assembly"},
    "source": {"up": "source_controls", "down": "output", "right": "assembly"},
    "assembly": {"up": "compiler", "down": "includes", "left": "source"},
    "output": {"up": "source", "down": "mirror_path", "right": "includes"},
    "includes": {"up": "assembly", "down": "directory", "left": "output"},
    "includes_filters": {"up": "assembly", "down": "directory", "left": "output"},
    "save": {"down": "directory", "left": "mirror"},
    "directory": {"left": "mirror_path"},
    "mirror": {"down": "mirror_path", "right": "save"},
    "mirror_path": {"right": "directory"},
}
LINE_CLIPBOARD_ACTIONS = ("cut", "copy", "paste")


@dataclass(frozen=True)
class Action:
    name: str
    value: str = ""
    key: Key | None = None
    row: int = 0
    column: int = 0
    lines: int = 0


class InputRouter:
    def __init__(self):
        self.focus = "source"
        self.last_lower_pane = "output"
        self.selected = {}

    def active_control(self, group: str, controls):
        enabled = tuple(control.action for control in controls if control.enabled)
        if not enabled:
            return None
        saved = self.selected.get(group)
        return saved if saved in enabled else enabled[0]

    def route(self, event, groups, screen) -> Action | None:
        layout = screen.layout
        if isinstance(event, Key) and event.name == "quit":
            return Action("quit")
        if isinstance(event, Key) and event.name in ("footer_help", "footer_options", "footer_info"):
            return Action("footer_mode", event.name.removeprefix("footer_"))
        if isinstance(event, Key) and event.name == "escape":
            return Action("restore_maximize") if screen.maximized else None
        if layout is None:
            return None
        if isinstance(event, Click):
            return self.click(event, screen)
        if isinstance(event, Wheel):
            return self.wheel(event, layout)
        if event.name == "resize":
            return None
        if event.name.startswith("resize_"):
            return Action("resize", event.name.removeprefix("resize_"))
        if event.name == "run":
            return Action("run")
        if event.name.startswith("focus_"):
            if screen.maximized:
                return None
            self.move_focus(event.name.removeprefix("focus_"), groups)
            return None
        if event.name in LINE_CLIPBOARD_ACTIONS:
            return Action("activate", event.name) if self.focus in ("source", "source_controls") else None
        if self.focus in ("includes", "includes_filters"):
            if event.name == "tab":
                self.set_focus("includes_filters" if self.focus == "includes" else "includes")
                return None
            if event.name in ("undo", "redo"):
                return Action("activate", event.name)
        if self.focus in groups:
            return self.control_key(event, groups[self.focus])
        if self.focus == "directory" and event.name == "enter":
            return Action("activate", "export_md")
        if self.focus == "mirror_path" and event.name == "enter":
            return Action("activate", "connect")
        return Action(self.focus, key=event)

    def move_focus(self, direction: str, groups) -> None:
        if self.focus in ("save", "directory", "mirror", "mirror_path") and direction == "up":
            self.set_focus(self.last_lower_pane)
            return
        group = FOCUS_NEIGHBORS[self.focus].get(direction)
        while group in groups and self.active_control(group, groups[group]) is None:
            group = FOCUS_NEIGHBORS[group].get(direction)
        if group is not None:
            self.set_focus(group)

    def set_focus(self, group: str) -> None:
        self.focus = group
        if group in ("output", "includes", "includes_filters"):
            self.last_lower_pane = "output" if group == "output" else "includes"

    def control_key(self, key: Key, controls) -> Action | None:
        action = self.active_control(self.focus, controls)
        if action is None:
            return None
        if key.name in ("left", "right"):
            enabled = tuple(control.action for control in controls if control.enabled)
            change = -1 if key.name == "left" else 1
            index = max(0, min(len(enabled) - 1, enabled.index(action) + change))
            self.selected[self.focus] = enabled[index]
        elif key.name == "enter" or key == Key("text", " "):
            return Action("activate", action)
        return None

    def click(self, click: Click, screen) -> Action | None:
        maximize_hits = tuple(hit for hit in screen.hits if hit.action and hit.action.startswith("maximize_"))
        regular_hits = tuple(hit for hit in screen.hits if not hit.action or not hit.action.startswith("maximize_"))
        for hit in (*maximize_hits, *regular_hits):
            if hit.rect.contains(click.row, click.column):
                pane_was_active = self.focus in ("includes", "includes_filters")
                self.set_focus(hit.group)
                if hit.action is not None:
                    self.selected[hit.group] = hit.action
                    if hit.action.startswith("resize_"):
                        direction = hit.action.removeprefix("resize_")
                        if click.double and direction.endswith("left"):
                            direction += "_center"
                        elif click.double and direction.endswith("right"):
                            direction += "_max"
                        elif click.double and direction.endswith("up"):
                            direction += "_center"
                        elif click.double and direction.endswith("down"):
                            direction += "_min"
                        return Action("resize", direction)
                    if hit.group == "includes" and hit.action.startswith("include:") and not pane_was_active:
                        return Action("select_include", hit.action.removeprefix("include:"))
                    return Action("activate", hit.action)
                return Action(
                    "place_caret", hit.group,
                    row=click.row - hit.rect.row, column=click.column - hit.rect.column,
                )
        return None

    def wheel(self, event: Wheel, layout) -> Action | None:
        for group in ("source", "assembly", "output", "includes"):
            if getattr(layout, group).contains(event.row, event.column):
                return Action("scroll_lines", group, lines=event.steps * WHEEL_LINES)
        return None
