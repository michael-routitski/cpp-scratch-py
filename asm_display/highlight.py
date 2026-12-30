"""Style assembly mnemonics, declared functions, boundaries and operands."""

import re
from functools import lru_cache

from terminal_kernel.types import Row, Span, Style

FUNCTION_TYPE = re.compile(r'^\s*\.type\s+([^,\s]+)\s*,\s*[@%]function(?:\s|#|$)')
FUNCTION_REFERENCE = re.compile(r'^\s*\.(?:type|globl|global|weak|local)\s+([^,\s#]+)')
FUNCTION_LABEL = re.compile(r'^\s*([^\s:#]+):')
BOUNDARY = re.compile(r'^\s*(\.cfi_(?:startproc|endproc)|\.Lfunc_end\d+:|\.LFE\d+:)(?=\s|#|$)')
INSTRUCTION = re.compile(r'^[ \t]*([A-Za-z][A-Za-z0-9]*)(?=[ \t]|$)')
ASSEMBLY_TOKEN = re.compile(
    r'(?P<quoted>"(?:\\.|[^"\\])*")|(?P<comment>#[^\n]*)'
    r'|(?P<register>%[A-Za-z][A-Za-z0-9]*)|(?P<literal>\$[^ \t,()#"]+)',
)
TOKEN_STYLES = {
    "register": Style.DIRECTIVE,
    "literal": Style.PARENTHESIS,
    "comment": Style.ASM_COMMENT,
}


def find_function_names(lines) -> frozenset[str]:
    """Inventory explicit function declarations before rendering any lines."""
    return frozenset(match.group(1) for line in lines if (match := FUNCTION_TYPE.match(line)))


def structural_span(line, function_names):
    """Identify a declaration, definition, boundary, or instruction at line start."""
    match = BOUNDARY.match(line)
    if match:
        return match.start(1), match.end(1), Style.BRACE
    match = FUNCTION_REFERENCE.match(line)
    if match and match.group(1) in function_names:
        return match.start(1), match.end(1), Style.BRACE
    match = FUNCTION_LABEL.match(line)
    if match and (match.group(1) in function_names or match.group(1) == "main"):
        return match.start(1), match.end(), Style.BRACE
    match = INSTRUCTION.match(line)
    if match:
        return match.start(1), match.end(1), Style.TYPE
    return None


@lru_cache(maxsize=256)
def highlight_assembly(line: str, function_names: frozenset[str] = frozenset()) -> Row:
    ranges = [(m.start(), m.end(), TOKEN_STYLES.get(m.lastgroup, Style.CONTENT))
              for m in ASSEMBLY_TOKEN.finditer(line)]
    special = structural_span(line, function_names)
    if special:
        ranges.append(special)
    spans = []
    end = 0
    for start, stop, style in sorted(ranges):
        if start > end:
            spans.append(Span(line[end:start], Style.CONTENT))
        if start >= end:
            spans.append(Span(line[start:stop], style))
            end = stop
    if end < len(line):
        spans.append(Span(line[end:], Style.CONTENT))
    return tuple(spans)
