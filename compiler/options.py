"""Own driver selection and persistent per-family compiler option settings."""

from dataclasses import dataclass, field, replace
from pathlib import Path

from compiler.models import CompilerDriver, CompilerInventory, CompilerOptions
from config.settings import COMPILER_FAMILIES, OPTIMIZATIONS, PREFERRED_COMPILER_FAMILY


@dataclass
class CompilerSelection:
    inventory: CompilerInventory | None = None
    selected: CompilerDriver | None = None
    by_family: dict[str, CompilerOptions] = field(
        default_factory=lambda: {family: CompilerOptions() for family in COMPILER_FAMILIES},
    )
    revision: int = 0

    def load(self, inventory: CompilerInventory, preferred: Path | None = None) -> None:
        self.inventory = inventory
        first_driver = next(iter(inventory.drivers), None)
        fallback = next(
            (driver for driver in inventory.drivers if driver.family == PREFERRED_COMPILER_FAMILY), first_driver,
        )
        self.selected = next((driver for driver in inventory.drivers if driver.path == preferred), fallback)
        self.revision += 1

    @property
    def options(self) -> CompilerOptions:
        return self.by_family[self.selected.family] if self.selected else CompilerOptions()

    def select(self, path: str) -> None:
        if self.inventory is None:
            return
        driver = next((entry for entry in self.inventory.drivers if str(entry.path) == path), None)
        if driver is not None and driver != self.selected:
            self.selected = driver
            self.revision += 1

    def change_option(self, flag: str) -> None:
        if self.selected is None or flag not in self.selected.supported_options:
            return
        if flag in OPTIMIZATIONS:
            options = replace(self.options, optimization=flag)
        elif flag == "-g":
            options = replace(self.options, debug=not self.options.debug)
        else:
            return
        if options != self.options:
            self.by_family[self.selected.family] = options
            self.revision += 1
