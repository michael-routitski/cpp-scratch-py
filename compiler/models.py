"""Define compiler inventory, option settings, and immutable run data."""

from dataclasses import dataclass
from pathlib import Path

from config.settings import DEFAULT_DEBUG, DEFAULT_OPTIMIZATION, OPTIMIZATIONS


@dataclass(frozen=True)
class CompilerDriver:
    family: str
    version: str | None
    path: Path
    supported_options: tuple[str, ...] = (*OPTIMIZATIONS, "-g")


@dataclass(frozen=True)
class CompilerInventory:
    drivers: tuple[CompilerDriver, ...]
    diagnostics: tuple[str, ...] = ()


@dataclass(frozen=True)
class CompilerOptions:
    optimization: str = DEFAULT_OPTIMIZATION
    debug: bool = DEFAULT_DEBUG

    def flags(self) -> tuple[str, ...]:
        return (self.optimization, "-g") if self.debug else (self.optimization,)


@dataclass(frozen=True)
class RunRequest:
    source: str
    driver: CompilerDriver
    options: CompilerOptions


@dataclass(frozen=True)
class RunResult:
    source: str
    command: str
    success: bool
    stage: str
    assembly: tuple[str, ...] = ()
    output: tuple[str, ...] = ()
    exit_code: int | None = None
    program_executed: bool = False
    build_warnings: bool = False


def text_lines(text: str) -> tuple[str, ...]:
    """Preserve exact LF boundaries when the lines are joined for export."""
    return tuple(text.split("\n")) if text else ()
