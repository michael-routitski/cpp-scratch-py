"""Read and overwrite the installation-local source and pane layout state."""

from dataclasses import dataclass
from pathlib import Path


LAYOUT_FILENAME = ".cpp-scratch-layout.txt"
SOURCE_FILENAME = ".cpp-scratch-source.cpp"


@dataclass(frozen=True)
class LayoutState:
    horizontal_percent: float
    vertical_percent: float


class Persistence:
    def __init__(self, files, installation_dir: Path):
        self.files = files
        self.installation_dir = installation_dir
        self.layout_path = installation_dir / LAYOUT_FILENAME
        self.source_path = installation_dir / SOURCE_FILENAME

    def load_layout(self) -> LayoutState | None:
        try:
            text = self.files.read_text(self.layout_path)
        except (OSError, RuntimeError, UnicodeError, ValueError, TypeError, AttributeError):
            return None
        if not isinstance(text, str):
            return None
        values = {}
        for line in text.splitlines():
            name, separator, value = line.partition("=")
            if separator and name in ("H_PCT", "V_PCT"):
                try:
                    values[name] = float(value.strip())
                except ValueError:
                    return None
        horizontal, vertical = values.get("H_PCT"), values.get("V_PCT")
        if not valid_percentage(horizontal) or not valid_percentage(vertical):
            return None
        return LayoutState(horizontal, vertical)

    def load_source(self) -> str | None:
        try:
            text = self.files.read_text(self.source_path)
        except (OSError, RuntimeError, UnicodeError, ValueError, TypeError, AttributeError):
            return None
        return text if isinstance(text, str) else None

    def save_layout(self, state: LayoutState) -> None:
        text = f"H_PCT={state.horizontal_percent:g}\nV_PCT={state.vertical_percent:g}\n"
        self._write(self.layout_path, text)

    def save_source(self, source: str) -> None:
        self._write(self.source_path, source)

    def _write(self, path: Path, text: str) -> None:
        try:
            self.files.write_text(path, text)
        except (OSError, RuntimeError, UnicodeError, ValueError, TypeError, AttributeError):
            return


def valid_percentage(value: float | None) -> bool:
    return value is not None and 0.0 < value < 1.0
