# Compiler specification

## Overview

`compiler` discovers local GCC/Clang C++ drivers, owns selection and flags, runs isolated build/assembly/execution stages, and publishes immutable inventory and result data. File operations use the file kernel. The current POSIX process backend is a legacy exception to the `*_kernel` boundary; keep its interface isolated and move its OS-specific mechanics into an appropriate kernel during an in-scope refactor.

## Discovery and options

Search ordered `PATH` for executable regular files or symlinks named `g++`, `clang++`, or version-suffixed forms such as `g++-12` and `clang++-19` with numeric dotted suffixes. Honor normal PATH precedence. Probe each using `--version` and a two-second timeout; identify family, parse its banner version, or show `version unknown` if the family is identifiable but no token is found. Skip failed probes and retain diagnostics when no driver is usable. No package-manager or full-filesystem scan is required.

Deduplicate aliases by canonical target within each family, preferring the unversioned PATH spelling or otherwise the first match, while retaining the chosen absolute invocation path and `clang++` basename. List GCC before Clang; within each family list unversioned first, then versioned drivers in descending numeric version order, using name and PATH order for ties. Disambiguate matching displayed versions with basename and, if necessary, path. Select the first Clang, or first GCC if none. A missing family is unavailable; neither family leaves editing/export usable and Run reports a missing-driver diagnostic without a fictitious command.

Support ordered options `-O0`, `-O1`, `-O2`, `-O3`, `-Os`, `-g`. Exactly one optimization is selected, initially `-O0`; `-g` starts enabled and toggles independently. Retain per-family options across version and family switches; changes apply to the next run. The footer representation is specified in [options_display](../options_display/SPEC.options_display.md).

## Run stages and results

Use a unique temporary directory per run with `main.cpp`, `main.s` and `main`. Snapshot source, selected driver and flags on acceptance and write source as UTF-8. Use C++17 and argument vectors with the temporary directory as working directory:

1. Build: `<driver> -std=c++17 <flags> <absolute-main.cpp> -o <absolute-main>`.
2. If successful, generate assembly with the same flags, adding `-S` and outputting `<absolute-main.s>`; read it only after success.
3. If successful, execute `main` with stdin closed. All compiler stages also use closed stdin.

Record the exact primary build argv serialized using POSIX shell quoting, including when process launch fails. Keep the command blank for earlier failures. Merge stderr into stdout within each process and concatenate stage output in order, separating nonempty chunks when needed. Record exit code, stage, whether execution was reached, warnings, source snapshot, exact command, assembly and output in immutable line sequences. Preserve line boundaries for export. Retain generated assembly on runtime failure, and prevent later stages after an earlier failure.

Use 15 seconds per compiler stage and five seconds for the executable. Bound total captured output at 1 MiB and assembly at 4 MiB; continue draining and mark truncation. On timeout or cancellation, terminate and reap the subprocess group, then clean up the temporary directory. Include concise stage-specific diagnostics for OS errors, signals, nonzero status and timeouts. Compiler warnings are retained and flagged even if the build succeeds. The output display classifies statuses; application publishes a coherent result on the main thread.

## Files

- `models.py`: immutable driver, inventory, options, request and result structures.
- `discovery.py`: candidate probing, parsing, deduplication and ordering.
- `options.py`: driver selection and per-family option state.
- `build.py`, `assembly.py`: build invocation and assembly generation/read.
- `run.py`: stage sequencing, output aggregation and result creation.
- `process_posix.py`: existing legacy POSIX process launch, quoting, bounded capture, timeouts and cancellation; migrate platform-specific mechanics into an appropriate kernel when refactoring this boundary.

## Bit Calc execution

`bitcalc_run.py` uses the selected driver and flags, unique run directory, existing build and bounded process APIs, cancellation and timeouts. Compile and execute only (no assembly); parse exactly nine labeled binary register lines in a–h, r order from the generated program, requiring a complete valid frame and successful exit. Return an immutable result with all nine register values or diagnostics, never partially update memory. Keep build diagnostics separate from runtime protocol; errors and truncation cannot publish register values.
