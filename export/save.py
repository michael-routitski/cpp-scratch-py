"""Resolve the export path and publish the formatted snapshot through the file backend."""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from config.settings import CPP_EXPORT_FILENAME_FORMAT, EXPORT_FILENAME_FORMAT
from export.markdown import ExportSnapshot, format_markdown


@dataclass(frozen=True)
class SaveResult:
    message: str
    path: Path | None = None


def resolve_output_path(path_text: str, filename_format: str, base: Path, started: datetime, files):
    """Resolve either an exact .md/.cpp target or a directory plus generated filename."""
    trimmed = path_text.strip()
    if trimmed.lower().endswith((".md", ".cpp")):
        path = files.resolve_path(trimmed, base)
        if not path.parent.is_dir():
            raise FileNotFoundError(str(path.parent))
        return path
    directory = files.resolve_directory(trimmed, base)
    return directory / started.strftime(filename_format)


def save_snapshot(snapshot: ExportSnapshot, directory: str, base: Path, started: datetime, files):
    try:
        path = resolve_output_path(directory, EXPORT_FILENAME_FORMAT, base, started, files)
        files.publish_text(path, format_markdown(snapshot))
    except FileExistsError:
        return SaveResult("A file already exists for this second")
    except FileNotFoundError:
        return SaveResult("Export directory does not exist")
    except (OSError, RuntimeError, ValueError) as error:
        return SaveResult(str(error))
    return SaveResult(f"Saved {path.name}", path)


def save_cpp(source: str, directory: str, base: Path, started: datetime, files):
    try:
        path = resolve_output_path(
            directory, CPP_EXPORT_FILENAME_FORMAT, base, started, files,
        )
        files.publish_text(path, source)
    except FileExistsError:
        return SaveResult("A file already exists for this second")
    except FileNotFoundError:
        return SaveResult("Export directory does not exist")
    except (OSError, RuntimeError, ValueError) as error:
        return SaveResult(str(error))
    return SaveResult(f"Saved {path.name}", path)
