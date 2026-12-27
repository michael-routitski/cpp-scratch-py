"""Resolve the export path and publish the formatted snapshot through the file backend."""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from config.settings import EXPORT_FILENAME_FORMAT
from export.markdown import ExportSnapshot, format_markdown


@dataclass(frozen=True)
class SaveResult:
    message: str
    path: Path | None = None


def save_snapshot(snapshot: ExportSnapshot, directory: str, base: Path, started: datetime, files):
    filename = started.strftime(EXPORT_FILENAME_FORMAT)
    try:
        path = files.resolve_directory(directory, base) / filename
        files.publish_text(path, format_markdown(snapshot))
    except FileExistsError:
        return SaveResult("A file already exists for this second")
    except FileNotFoundError:
        return SaveResult("Export directory does not exist")
    except (OSError, RuntimeError, ValueError) as error:
        return SaveResult(str(error))
    return SaveResult(f"Saved {filename}", path)
