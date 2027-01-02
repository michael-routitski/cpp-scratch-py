"""Compile and execute a calculator snapshot without generating assembly."""

from compiler.build import build_command, build_executable
from compiler.models import RunRequest
from compiler.run import clean_output
from config.settings import OUTPUT_LIMIT, PROGRAM_TIMEOUT
from tools_display.bitcalc import BitCalcResult, parse_registers


def failure(stage, result) -> BitCalcResult:
    reason = result.error or ("output truncated" if result.truncated else "nonzero exit")
    diagnostic = f"{stage}: {reason}"
    return BitCalcResult(diagnostics=(diagnostic, *clean_output(result.output).splitlines()))


def run_bitcalc(request: RunRequest, files, processes, cancel) -> BitCalcResult:
    try:
        with files.run_directory() as directory:
            files.write_source(directory / "main.cpp", request.source)
            return execute_calculator(request, directory, processes, cancel)
    except OSError as error:
        return BitCalcResult(diagnostics=(f"Calculator: {error}",))


def execute_calculator(request, directory, processes, cancel) -> BitCalcResult:
    build = build_executable(processes, build_command(request, directory), directory, OUTPUT_LIMIT, cancel)
    if build.error or build.truncated or build.returncode != 0:
        return failure("Build", build)
    program = processes.execute(
        (str(directory / "main"),), directory, PROGRAM_TIMEOUT, OUTPUT_LIMIT - len(build.output), cancel,
    )
    if program.error or program.truncated or program.returncode != 0:
        return failure("Execution", program)
    try:
        registers = parse_registers(program.output)
    except ValueError as error:
        return BitCalcResult(diagnostics=(f"Execution: {error}", *clean_output(program.output).splitlines()))
    return BitCalcResult(registers, tuple(clean_output(build.output).splitlines()))
