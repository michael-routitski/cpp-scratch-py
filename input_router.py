"""Track focus and translate keyboard and mouse input into application actions."""

from dataclasses import dataclass

from terminal_kernel.types import Click, Key, Wheel

FOCUS_ORDER = ("compiler", "options", "source_controls", "source", "assembly", "output", "save", "directory")
LINE_CLIPBOARD_ACTIONS = ("cut", "copy", "paste")
WHEEL_LINES = 3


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
        if layout is None:
            return None
        if isinstance(event, Click):
            return self.click(event, screen)
        if isinstance(event, Wheel):
            return self.wheel(event, layout)
        if event.name == "resize":
            return None
        if event.name == "run":
            return Action("run")
        if event.name in ("focus_next", "focus_previous"):
            self.cycle_focus(groups, -1 if event.name == "focus_previous" else 1)
            return None
        if event.name in LINE_CLIPBOARD_ACTIONS:
            return Action("activate", event.name) if self.focus in ("source", "source_controls") else None
        if self.focus in groups:
            return self.control_key(event, groups[self.focus])
        if self.focus == "directory" and event.name == "enter":
            return Action("activate", "save")
        return Action(self.focus, key=event)

    def cycle_focus(self, groups, direction: int) -> None:
        start = FOCUS_ORDER.index(self.focus)
        for step in range(1, len(FOCUS_ORDER) + 1):
            group = FOCUS_ORDER[(start + step * direction) % len(FOCUS_ORDER)]
            if group not in groups or self.active_control(group, groups[group]) is not None:
                self.focus = group
                return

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
        for hit in screen.hits:
            if hit.rect.contains(click.row, click.column):
                self.focus = hit.group
                if hit.action is not None:
                    self.selected[hit.group] = hit.action
                    return Action("activate", hit.action)
                return Action(
                    "place_caret", hit.group,
                    row=click.row - hit.rect.row, column=click.column - hit.rect.column,
                )
        return None

    def wheel(self, event: Wheel, layout) -> Action | None:
        for group in ("source", "assembly", "output"):
            if getattr(layout, group).contains(event.row, event.column):
                return Action("scroll_lines", group, lines=event.steps * WHEEL_LINES)
        return None
