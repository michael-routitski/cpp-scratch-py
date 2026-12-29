"""Format C-like source with whitespace cleanup and brace-depth indentation."""

import re

from code_editor.highlight import code_characters


LEADING_WHITESPACE = re.compile(r"^[ \t]*")


def format_source(text: str) -> str:
    """Return a deterministic, dependency-free formatting pass over source text."""
    lines = text.split("\n")
    braces = _braces_by_line(lines)
    formatted = []
    indentation = [None]
    for row, line in enumerate(lines):
        line, leading_width = collapse_interior_spaces(line)
        if not line.strip():
            formatted.append("")
            continue
        formatted_line, indentation = format_indented_line(
            line, leading_width, braces.get(row, ()), indentation,
        )
        formatted.append(formatted_line)
    return collapse_blank_lines(formatted)


def _braces_by_line(lines: list[str]) -> dict[int, tuple[str, ...]]:
    braces: dict[int, list[str]] = {}
    for position, character in code_characters(lines):
        if character in "{}":
            braces.setdefault(position.row, []).append(character)
    return {row: tuple(values) for row, values in braces.items()}


def collapse_interior_spaces(line: str) -> tuple[str, int]:
    """Collapse code spacing while preserving leading whitespace and spaces before `=`."""
    leading = LEADING_WHITESPACE.match(line).group()
    body = line[len(leading):]
    output = []
    index = 0
    in_string = in_character = False
    while index < len(body):
        character = body[index]
        following = body[index + 1] if index + 1 < len(body) else ""
        if not in_string and not in_character and character == "/" and following == "/":
            output.append(body[index:])
            break
        if character == "\\" and (in_string or in_character):
            output.append(body[index:index + 2])
            index += 2
            continue
        if character == '"' and not in_character:
            in_string = not in_string
            output.append(character)
            index += 1
            continue
        if character == "'" and not in_string:
            in_character = not in_character
            output.append(character)
            index += 1
            continue
        if character == " " and not in_string and not in_character:
            stop = index + 1
            while stop < len(body) and body[stop] == " ":
                stop += 1
            next_character = body[stop] if stop < len(body) else ""
            output.append(body[index:stop] if next_character == "=" else " ")
            index = stop
            continue
        output.append(character)
        index += 1
    return "".join(output).rstrip(" "), len(leading)


def format_indented_line(
    line: str, leading_width: int, braces: tuple[str, ...], indentation: list[int | None],
) -> tuple[str, list[int | None]]:
    """Apply the current brace indentation and update it for this line's braces."""
    starts_with_close = line.lstrip().startswith("}") and braces
    close_indent = None
    if starts_with_close and len(indentation) > 1:
        close_indent = indentation[-1] - 4
        indentation = indentation[:-1]
    if len(indentation) > 1:
        indent = indentation[-1]
    elif close_indent is not None:
        indent = close_indent
    else:
        indent = leading_width
    content = line.lstrip(" \t")
    formatted = " " * indent + content
    skip_close = starts_with_close
    for brace in braces:
        if brace == "}":
            if skip_close:
                skip_close = False
            elif len(indentation) > 1:
                indentation = indentation[:-1]
        else:
            parent_indent = indentation[-1] if len(indentation) > 1 else indent
            indentation = [*indentation, parent_indent + 4]
    return formatted, indentation


def collapse_blank_lines(lines: list[str]) -> str:
    """Keep at most one blank line between nonblank source lines."""
    result = []
    blank_pending = False
    for line in lines:
        if not line:
            if not blank_pending:
                result.append("")
            blank_pending = True
            continue
        result.append(line)
        blank_pending = False
    return "\n".join(result)
