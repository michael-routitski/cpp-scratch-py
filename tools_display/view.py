"""Switch between independent tool views and expose their active controls."""

from application.control_rows import ControlRow
from terminal_kernel.types import Control
from tools_display.bitcalc_view import BitCalcView
from tools_display.includes_view import IncludesView


class ToolsView:
    def __init__(self):
        self.mode = "includes"
        self.includes = IncludesView()
        self.bitcalc = BitCalcView()

    def switch(self, mode: str) -> None:
        if not self.bitcalc.state.running and mode in ("includes", "bitcalc"):
            self.mode = mode

    @property
    def line_count(self) -> int:
        return len(self.includes.entries) if self.mode == "includes" else self.bitcalc.line_count

    def controls(self, can_run: bool) -> ControlRow:
        running = self.bitcalc.state.running
        modes = tuple(
            Control(f"tool:{mode}", f"[{label}{'*' if self.mode == mode else ''}]", not running)
            for mode, label in (("includes", "Includes"), ("bitcalc", "Bcalc"))
        )
        if self.mode == "includes":
            return ControlRow("Tools ", (*modes, *self.includes.filters().controls),
                              separators_after=("tool:bitcalc",))
        state = self.bitcalc.state
        return ControlRow("Tools ", (*modes,
                               Control("bitcalc_history_back", "[Hist B]", state.can_history_back),
                               Control("bitcalc_history_forward", "[Hist F]", state.can_history_forward),
                               Control("bitcalc_reset", "[Reset]", not running),
                               Control("bitcalc_run", "[Run]", can_run and not running)),
                          fixed_text=" Running..." if running else "",
                          separators_after=("tool:bitcalc",))
