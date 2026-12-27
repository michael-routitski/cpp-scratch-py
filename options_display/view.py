"""Build both compiler menu rows from inventory and option selection."""

from collections import Counter

from compiler.models import FAMILIES
from control_rows import ControlRow
from terminal_kernel.types import Control, Style


class OptionsView:
    def __init__(self):
        self._revision = None
        self._rows = ()

    def rows(self, selection):
        if selection.revision != self._revision:
            self._rows = make_rows(selection)
            self._revision = selection.revision
        return self._rows


def make_rows(selection) -> tuple[ControlRow, ControlRow]:
    if selection.inventory is None:
        return compiler_menu("Compiler: ", "detecting..."), compiler_menu("Compiler options: ", "detecting...")
    drivers = selection.inventory.drivers
    compiler_row = ControlRow(
        "Compiler: ", driver_controls(drivers, selection.selected), "   ", prefix_style=Style.LABEL,
    )
    if selection.selected is None:
        return compiler_row, compiler_menu("Compiler options: ", "unavailable")
    checked = selection.options.flags()
    controls = tuple(
        Control(f"flag:{flag}", checkbox(flag, flag in checked))
        for flag in selection.selected.supported_options
    )
    return compiler_row, ControlRow(
        f"{selection.selected.family} options: ", controls, " | ", prefix_style=Style.LABEL,
    )


def compiler_menu(label: str, text: str) -> ControlRow:
    return ControlRow(label, fixed_text=text, prefix_style=Style.LABEL)


def driver_controls(drivers, selected) -> tuple[Control, ...]:
    versions = Counter((driver.family, driver.version) for driver in drivers)
    names = Counter((driver.family, driver.version, driver.path.name) for driver in drivers)
    controls = []
    for family in FAMILIES:
        entries = [driver for driver in drivers if driver.family == family]
        if not entries:
            controls.append(Control(f"missing:{family}", checkbox(f"{family} unavailable", False), False))
        for driver in entries:
            label = f"{family} {driver.version or 'version unknown'}"
            if versions[family, driver.version] > 1:
                name = driver.path.name
                detail = str(driver.path) if names[family, driver.version, name] > 1 else name
                label += f" ({detail})"
            controls.append(Control(f"driver:{driver.path}", checkbox(label, driver == selected)))
    return tuple(controls)


def checkbox(label: str, checked: bool) -> str:
    return f"[{'x' if checked else ' '}] {label}"
