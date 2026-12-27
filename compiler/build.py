"""Construct and execute compiler commands shared by the two build stages."""

from pathlib import Path

from compiler.models import RunRequest
from config.settings import COMPILE_TIMEOUT, CPP_STANDARD


def compiler_args(request: RunRequest) -> tuple[str, ...]:
    return str(request.driver.path), f"-std={CPP_STANDARD}", *request.options.flags()


def build_command(request: RunRequest, directory: Path) -> tuple[str, ...]:
    return *compiler_args(request), str(directory / "main.cpp"), "-o", str(directory / "main")


def build_executable(processes, argv, directory, budget, cancel):
    return processes.execute(argv, directory, COMPILE_TIMEOUT, budget, cancel)
