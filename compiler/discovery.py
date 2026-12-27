"""Discover, probe, deduplicate, and order GCC and Clang C++ drivers."""

import re
from pathlib import Path
from threading import Event

from compiler.models import CompilerDriver, CompilerInventory
from config.settings import COMPILER_FAMILIES, PROBE_OUTPUT_LIMIT, PROBE_TIMEOUT

DRIVER_NAME = re.compile(r"(?:g\+\+|clang\+\+)(?:-\d+(?:\.\d+)*)?")
PREFERRED_NAMES = {"gcc": "g++", "clang": "clang++"}
BANNER_FAMILIES = {
    "gcc": re.compile(r"\b(?:g\+\+|gcc)(?:-\d+(?:\.\d+)*)?(?=\s|$)", re.I),
    "clang": re.compile(r"\b(?:clang(?:\+\+)?)\s+version\b", re.I),
}
VERSION = re.compile(r"^\s*(?:version\s+)?(\d+(?:\.\d+)*)(?![\w.])", re.I)


def discover_compilers(files, processes, cwd: Path, cancel: Event) -> CompilerInventory:
    found = {}
    diagnostics = []
    for path, target in files.executable_candidates(DRIVER_NAME):
        if cancel.is_set():
            break
        # Prefer the original C++ driver spelling when the same file has aliases.
        result = processes.execute((str(path), "--version"), cwd, PROBE_TIMEOUT, PROBE_OUTPUT_LIMIT, cancel)
        driver = parse_banner(path, result.output) if not result.error else None
        if driver is None:
            diagnostics.append(f"{path.name}: {result.error or 'unrecognized compiler banner'}")
            continue
        identity = driver.family, target
        if identity not in found or path.name == PREFERRED_NAMES[driver.family]:
            found[identity] = driver
    return CompilerInventory(order_drivers(found.values()), tuple(diagnostics))


def parse_banner(path: Path, output: bytes) -> CompilerDriver | None:
    for line in output.decode("utf-8", errors="replace").splitlines():
        for family in ("clang", "gcc"):
            match = BANNER_FAMILIES[family].search(line)
            if match:
                details = re.sub(r"\([^)]*\)", " ", line[match.end():])
                version = VERSION.match(details)
                return CompilerDriver(family, version.group(1) if version else None, path)
    return None


def order_drivers(drivers) -> tuple[CompilerDriver, ...]:
    # Stable sorts preserve discovery order when version and executable name match.
    ordered = sorted(drivers, key=lambda driver: driver.path.name)
    ordered.sort(key=version_numbers, reverse=True)
    ordered.sort(key=lambda driver: (
        COMPILER_FAMILIES.index(driver.family), driver.path.name != PREFERRED_NAMES[driver.family],
    ))
    return tuple(ordered)


def version_numbers(driver: CompilerDriver) -> tuple[int, ...]:
    suffix = driver.path.name.removeprefix(PREFERRED_NAMES[driver.family] + "-")
    version = driver.version or (suffix if re.fullmatch(r"\d+(?:\.\d+)*", suffix) else "")
    return tuple(map(int, version.split("."))) if version else ()
