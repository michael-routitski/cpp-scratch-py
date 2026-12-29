"""Provide POSIX filesystem operations for discovery, run workspaces, and export."""

import os
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory


@dataclass(frozen=True)
class FileStamp:
    modified_ns: int
    size: int
    inode: int


class PosixFiles:
    def current_directory(self) -> Path:
        return Path.cwd()

    def executable_candidates(self, pattern):
        """Yield matching callable files in shell PATH precedence."""
        seen = set()
        for directory in os.get_exec_path():
            try:
                entries = sorted(Path(directory).iterdir())
            except OSError:
                continue
            for entry in entries:
                if entry.name in seen or not pattern.fullmatch(entry.name):
                    continue
                try:
                    if entry.is_file() and os.access(entry, os.X_OK):
                        target = entry.resolve(strict=True)
                        seen.add(entry.name)
                        yield entry.absolute(), target
                except (OSError, RuntimeError):
                    continue

    @contextmanager
    def run_directory(self):
        with TemporaryDirectory(prefix="cpp-scratch-") as folder:
            yield Path(folder).resolve()

    def write_source(self, path: Path, text: str) -> None:
        path.write_text(text, encoding="utf-8", newline="")

    def write_text(self, path: Path, text: str) -> None:
        """Overwrite a complete UTF-8 state file through the filesystem boundary."""
        path.write_text(text, encoding="utf-8", newline="")

    def read_bounded(self, path: Path, limit: int) -> tuple[bytes, bool]:
        with path.open("rb") as stream:
            data = stream.read(limit + 1)
        return data[:limit], len(data) > limit

    def resolve_directory(self, text: str, base: Path) -> Path:
        if not text:
            raise ValueError("Enter an export directory")
        path = Path(text)
        if text == "~" or text.startswith("~/"):
            path = path.expanduser()
        path = (base / path).resolve(strict=True)
        if not path.is_dir():
            raise NotADirectoryError(str(path))
        return path

    def resolve_file(self, text: str, base: Path) -> Path:
        if not text:
            raise ValueError("Enter a C++ file path")
        path = Path(text).expanduser()
        path = (base / path).resolve(strict=True)
        if not path.is_file():
            raise ValueError(f"Not a file: {path}")
        return path

    def resolve_path(self, text: str, base: Path) -> Path:
        """Resolve a user-supplied output path without requiring the file to exist."""
        if not text:
            raise ValueError("Enter an export directory or filename")
        path = Path(text).expanduser()
        return (base / path).resolve()

    def read_text(self, path: Path) -> str:
        return path.read_text(encoding="utf-8")

    def file_stamp(self, path: Path) -> FileStamp:
        stat = path.stat()
        return FileStamp(stat.st_mtime_ns, stat.st_size, stat.st_ino)

    def publish_text(self, path: Path, text: str) -> None:
        """Publish a complete UTF-8 file without replacing an existing name."""
        temporary_path = None
        try:
            with NamedTemporaryFile(
                dir=path.parent, prefix=".cpp-scratch-", delete=False,
                mode="w", encoding="utf-8", newline="\n",
            ) as stream:
                temporary_path = Path(stream.name)
                stream.write(text)
            os.link(temporary_path, path)
        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)
