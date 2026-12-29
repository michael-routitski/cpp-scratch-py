"""Tokenize C++ source lines and locate matching brackets without changing text."""

import re
from functools import lru_cache

from code_editor.buffer import Position
from terminal_kernel.types import Row, Span, Style


TOKEN_PATTERN = re.compile(
    r'(?P<string>"(?:\\.|[^"\\])*")'
    r'|(?P<comment>//.*$)'
    r'|(?P<keyword>\b(?:namespace|class|struct|enum)\b)'
    r'|(?P<type>\b(?:u?int(?:8|16|32|64|128)?_t|intptr_t|uintptr_t|size_t|ptrdiff_t|'
    r'char8_t|char16_t|char32_t|wchar_t|unsigned|signed|short|long|int|bool|char|'
    r'float|double|void)\b)'
    r'|(?P<semicolon>;)'
    r'|(?P<parenthesis>[()\[\]])'
    r'|(?P<brace>[{}])'
)

TOKEN_STYLES = {
    "string": Style.STRING,
    "comment": Style.COMMENT,
    "keyword": Style.KEYWORD,
    "type": Style.TYPE,
    "semicolon": Style.SEMICOLON,
    "parenthesis": Style.PARENTHESIS,
    "brace": Style.BRACE,
}
OPENING_BRACKETS = {"(": ")", "[": "]", "{": "}"}


@lru_cache(maxsize=256)
def highlight_line(line: str, directive: bool | None = None) -> Row:
    """Return syntax spans while preserving every source character."""
    if directive is None:
        directive = line.lstrip().startswith("#")
    if directive:
        return highlight_directive(line)
    spans = []
    end = 0
    for match in TOKEN_PATTERN.finditer(line):
        if match.start() > end:
            spans.append(Span(line[end:match.start()], Style.CONTENT))
        spans.append(Span(match.group(), TOKEN_STYLES[match.lastgroup]))
        end = match.end()
    if end < len(line):
        spans.append(Span(line[end:], Style.CONTENT))
    return tuple(spans)


def highlight_directive(line: str) -> Row:
    """Keep preprocessor text magenta while preserving strings and comments."""
    spans = []
    start = index = 0
    while index < len(line):
        if line.startswith("//", index):
            if index > start:
                spans.append(Span(line[start:index], Style.DIRECTIVE))
            spans.append(Span(line[index:], Style.COMMENT))
            return tuple(spans)
        if line[index] != '"':
            index += 1
            continue
        if index > start:
            spans.append(Span(line[start:index], Style.DIRECTIVE))
        end = index + 1
        while end < len(line):
            if line[end] == "\\":
                end += 2
            elif line[end] == '"':
                end += 1
                break
            else:
                end += 1
        spans.append(Span(line[index:end], Style.STRING))
        index = start = end
    if start < len(line):
        spans.append(Span(line[start:], Style.DIRECTIVE))
    return tuple(spans)


def highlight_error_suffix(spans, column: int):
    """Overlay the error background from a source character through the line end."""
    result = []
    offset = 0
    for span in spans:
        end = offset + len(span.text)
        if end <= column:
            result.append(span)
        elif offset >= column:
            result.append(Span(span.text, Style.ERROR_LINE))
        else:
            split = column - offset
            result.extend((Span(span.text[:split], span.style), Span(span.text[split:], Style.ERROR_LINE)))
        offset = end
    return tuple(span for span in result if span.text)


def highlight_matching_bracket(spans, column: int):
    """Make the matching closing bracket full-white and bold."""
    return overlay_style(spans, column, Style.MATCHING_BRACKET)


def overlay_style(spans, column: int, style: Style):
    result = []
    offset = 0
    for span in spans:
        end = offset + len(span.text)
        if end <= column or offset > column:
            result.append(span)
        else:
            split = column - offset
            if split:
                result.append(Span(span.text[:split], span.style))
            result.append(Span(span.text[split:split + 1], style))
            if split + 1 < len(span.text):
                result.append(Span(span.text[split + 1:], span.style))
        offset = end
    return tuple(span for span in result if span.text)


def highlight_selection(spans, start: int, end: int):
    """Apply the selection style to a character interval while preserving text."""
    result = []
    offset = 0
    for span in spans:
        span_end = offset + len(span.text)
        if span_end <= start or offset >= end:
            result.append(span)
        else:
            before = max(0, start - offset)
            selected_start = min(len(span.text), before)
            selected_end = min(len(span.text), max(0, end - offset))
            if selected_start:
                result.append(Span(span.text[:selected_start], span.style))
            if selected_end > selected_start:
                result.append(Span(span.text[selected_start:selected_end], Style.SELECTION))
            if selected_end < len(span.text):
                result.append(Span(span.text[selected_end:], span.style))
        offset = span_end
    return tuple(span for span in result if span.text)


def find_matching_bracket(lines: list[str] | tuple[str, ...], position: Position) -> Position | None:
    """Find the closing bracket for an opening bracket outside strings/comments."""
    if position.row >= len(lines) or position.column >= len(lines[position.row]):
        return None
    opening = lines[position.row][position.column]
    closing = OPENING_BRACKETS.get(opening)
    if closing is None:
        return None
    depth = 0
    for current, character in code_characters(lines):
        if current < position:
            continue
        if character == opening:
            depth += 1
        elif character == closing:
            depth -= 1
            if depth == 0:
                return current
    return None


def code_characters(lines: list[str] | tuple[str, ...]):
    """Yield source characters outside C++ strings and comments."""
    in_string = False
    in_char = False
    in_block_comment = False
    for row, line in enumerate(lines):
        column = 0
        while column < len(line):
            character = line[column]
            following = line[column + 1] if column + 1 < len(line) else ""
            if in_block_comment:
                if character == "*" and following == "/":
                    in_block_comment = False
                    column += 2
                else:
                    column += 1
                continue
            if in_string or in_char:
                if character == "\\":
                    column += 2
                elif (in_string and character == '"') or (in_char and character == "'"):
                    in_string = in_char = False
                    column += 1
                else:
                    column += 1
                continue
            if character == '"':
                in_string = True
                column += 1
            elif character == "'":
                in_char = True
                column += 1
            elif character == "/" and following == "/":
                break
            elif character == "/" and following == "*":
                in_block_comment = True
                column += 2
            else:
                yield Position(row, column), character
                column += 1
