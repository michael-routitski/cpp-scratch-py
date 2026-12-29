"""Style AT&T assembly tokens while leaving quoted text and stored assembly intact."""

import re
from functools import lru_cache

from terminal_kernel.types import Row, Span, Style

ASSEMBLY_TOKEN = re.compile(
    r'(?P<quoted>"(?:\\.|[^"\\])*")|(?P<comment>#[^\n]*)'
    r'|(?P<main>^[ \t]*main:(?!\w))|(?P<register>%[A-Za-z][A-Za-z0-9]*)'
    r'|(?P<literal>\$[^ \t,()#"]+)',
)
TOKEN_STYLES = {
    "register": Style.DIRECTIVE,
    "main": Style.BRACE,
    "literal": Style.PARENTHESIS,
    "comment": Style.ASM_COMMENT,
}


@lru_cache(maxsize=256)
def highlight_assembly(line: str) -> Row:
    spans = []
    end = 0
    for match in ASSEMBLY_TOKEN.finditer(line):
        if match.start() > end:
            spans.append(Span(line[end:match.start()], Style.CONTENT))
        spans.append(Span(match.group(), TOKEN_STYLES.get(match.lastgroup, Style.CONTENT)))
        end = match.end()
    if end < len(line):
        spans.append(Span(line[end:], Style.CONTENT))
    return tuple(spans)
