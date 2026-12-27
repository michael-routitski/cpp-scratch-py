"""Parse compiler diagnostics into source locations for visual error highlighting."""

import re
from dataclasses import dataclass


MAIN_CPP_LOCATION = re.compile(r"(?:^|[\s(])[^:\s()]*main\.cpp:(\d+):(\d+)\b")


@dataclass(frozen=True)
class SourceErrorLocation:
    row: int
    column: int


def parse_source_error(lines: tuple[str, ...]) -> SourceErrorLocation | None:
    """Return the first one-based main.cpp diagnostic converted to zero-based cells."""
    for line in lines:
        match = MAIN_CPP_LOCATION.search(line)
        if match:
            return SourceErrorLocation(max(0, int(match.group(1)) - 1), max(0, int(match.group(2)) - 1))
    return None
