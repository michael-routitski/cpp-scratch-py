"""Generate assembly with the selected compiler flags and read its bounded text."""

from compiler.build import COMPILE_TIMEOUT, compiler_args
from compiler.models import text_lines

ASSEMBLY_LIMIT = 4 * 1024 * 1024


def generate_assembly(processes, request, directory, budget, cancel):
    argv = (
        *compiler_args(request), "-S", str(directory / "main.cpp"),
        "-o", str(directory / "main.s"),
    )
    return processes.execute(argv, directory, COMPILE_TIMEOUT, budget, cancel)


def read_assembly_lines(files, directory) -> tuple[str, ...]:
    data, truncated = files.read_bounded(directory / "main.s", ASSEMBLY_LIMIT)
    text = data.decode("utf-8", errors="replace").replace("\r\n", "\n")
    if truncated:
        text = f"{text.rstrip(chr(10))}\n[Assembly truncated at 4 MiB]\n"
    return text_lines(text)
