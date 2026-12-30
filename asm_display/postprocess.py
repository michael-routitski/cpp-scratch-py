"""Load x86 instruction descriptions and annotate compiler-generated assembly."""

import csv
import re

from config.settings import (
    ASM_COMMENT_COLUMN, ASM_COMMENT_MAX_LENGTH, ASM_COMMENT_MIN_LENGTH, ASM_COMMENTS_PATH,
)
from terminal_kernel.text import cell_width

MNEMONIC = re.compile(r"^[ \t]*([A-Za-z][A-Za-z0-9]*)(?=[ \t]|$)")


def load_instruction_comments(path=ASM_COMMENTS_PATH):
    """Load the catalog once at startup; missing or invalid data disables annotation."""
    try:
        with path.open(encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream)
            if reader.fieldnames != ["instruction", "comment"]:
                return {}
            result = {}
            for row in reader:
                name, comment = row.get("instruction"), row.get("comment")
                if (not name or not re.fullmatch(r"[a-z][a-z0-9]*", name)
                        or not comment or not ASM_COMMENT_MIN_LENGTH <= len(comment) <= ASM_COMMENT_MAX_LENGTH
                        or name in result or None in row):
                    return {}
                result[name] = comment
            return result
    except (OSError, UnicodeError, csv.Error):
        return {}


def annotate_assembly(lines, comments):
    """Return annotated copies of known instructions without modifying input lines."""
    return tuple(annotate_line(line, comments) for line in lines)


def annotate_line(line, comments):
    match = MNEMONIC.match(line)
    if match is None or match.group(1) not in comments:
        return line
    description = comments[match.group(1)]
    if has_comment(line):
        return f"{line} | {description}"
    padding = " " * max(2, ASM_COMMENT_COLUMN - cell_width(line))
    return f"{line}{padding}# {description}"


def has_comment(line):
    """Recognize an assembler comment without confusing a quoted hash for one."""
    quoted = escaped = False
    for char in line:
        if escaped:
            escaped = False
        elif quoted and char == "\\":
            escaped = True
        elif char == '"':
            quoted = not quoted
        elif char == "#" and not quoted:
            return True
    return False
