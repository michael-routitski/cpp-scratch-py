"""Run the build, assembly, and program stages and return a single result."""

from dataclasses import dataclass, field

from compiler.assembly import generate_assembly, read_assembly_lines
from compiler.build import build_command, build_executable
from compiler.models import RunRequest, RunResult, text_lines
from config.settings import OUTPUT_LIMIT, OUTPUT_LIMIT_MIB, PROGRAM_TIMEOUT


@dataclass
class RunOutput:
    chunks: list[str] = field(default_factory=list)
    remaining: int = OUTPUT_LIMIT
    truncated: bool = False

    def collect(self, result) -> None:
        self.remaining -= len(result.output)
        self.truncated |= result.truncated
        if result.output:
            self.chunks.append(clean_output(result.output))

    def lines(self, diagnostic: str = "") -> tuple[str, ...]:
        chunks = list(self.chunks)
        if self.truncated:
            chunks.append(f"[Output truncated at {OUTPUT_LIMIT_MIB} MiB]\n")
        if diagnostic:
            chunks.append(f"{diagnostic}\n")
        text = ""
        for chunk in chunks:
            if text and not text.endswith("\n"):
                text += "\n"
            text += chunk
        return text_lines(text)


def clean_output(data: bytes) -> str:
    text = data.decode("utf-8", errors="replace").replace("\r\n", "\n")
    return "".join(
        char if char in "\t\n" or (ord(char) >= 32 and not 127 <= ord(char) <= 159)
        else f"\\x{ord(char):02x}"
        for char in text
    )


def run_source(request: RunRequest, files, processes, cancel) -> RunResult:
    try:
        with files.run_directory() as directory:
            files.write_source(directory / "main.cpp", request.source)
            return execute_stages(request, files, processes, directory, cancel)
    except OSError as error:
        return RunResult(request.source, "", False, "Source", output=(f"Source: {error}",))


def execute_stages(request, files, processes, directory, cancel) -> RunResult:
    output = RunOutput()
    argv = build_command(request, directory)
    command = processes.quote(argv) if not cancel.is_set() else ""
    build = build_executable(processes, argv, directory, output.remaining, cancel)
    output.collect(build)
    build_warnings = contains_warning(build.output)
    if build.error:
        return completed(
            request, command, "Build", output, build.error,
            exit_code=build.returncode, build_warnings=build_warnings,
        )

    assembly_result = generate_assembly(processes, request, directory, output.remaining, cancel)
    output.collect(assembly_result)
    build_warnings |= contains_warning(assembly_result.output)
    if assembly_result.error:
        return completed(
            request, command, "Assembly", output, assembly_result.error,
            exit_code=assembly_result.returncode, build_warnings=build_warnings,
        )
    try:
        assembly = read_assembly_lines(files, directory)
    except OSError as error:
        return completed(request, command, "Assembly", output, str(error), build_warnings=build_warnings)

    program = processes.execute(
        (str(directory / "main"),), directory, PROGRAM_TIMEOUT, output.remaining, cancel,
    )
    output.collect(program)
    return completed(
        request, command, "Execution", output, program.error, assembly,
        exit_code=program.returncode, program_executed=True, build_warnings=build_warnings,
    )


def completed(
    request, command, stage, output, error, assembly=(), *, exit_code=None,
    program_executed=False, build_warnings=False,
) -> RunResult:
    diagnostic = f"{stage}: {error}" if error else ""
    return RunResult(
        request.source, command, not error, stage, assembly, output.lines(diagnostic),
        exit_code, program_executed, build_warnings,
    )


def contains_warning(data: bytes) -> bool:
    """Detect compiler warnings before executable output is collected."""
    return "warning" in clean_output(data).lower()
