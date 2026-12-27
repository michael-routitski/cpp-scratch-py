"""Find explicit include directives and pick an insertion outside conditional blocks."""

import re
from dataclasses import dataclass

SOURCE_TOKEN = re.compile(
    r'R"(?P<delimiter>[^ ()\\\t\r\n]{0,16})\([\s\S]*?\)(?P=delimiter)"'
    r'|(?P<block>/\*[\s\S]*?(?:\*/|\Z))|//(?:\\\n|[^\n])*'
    r'|"(?:\\[\s\S]|[^"\\\n])*"|\'(?:\\[\s\S]|[^\'\\\n])*\''
    r'|^[ \t]*#[ \t]*(?P<directive>[A-Za-z_]\w*)',
    re.MULTILINE,
)
INCLUDE_OPERAND = re.compile(r'(?:[ \t]|\\\n|/\*[\s\S]*?\*/)*(?:<([^>\n]+)>|"([^"\n]+)")')
CONDITIONAL_OPEN = ("if", "ifdef", "ifndef")


@dataclass(frozen=True)
class IncludeScan:
    headers: frozenset[str]
    insertion_row: int


def inspect_includes(source: str) -> IncludeScan:
    headers = set()
    insertion = depth = row = offset = 0
    outer_open = 0
    includes_in_block = False
    for token in SOURCE_TOKEN.finditer(source):
        row += source.count("\n", offset, token.start())
        offset = token.start()
        directive = token.group("directive")
        if directive in CONDITIONAL_OPEN:
            if depth == 0:
                outer_open = row
                includes_in_block = False
            depth += 1
        elif directive == "endif" and depth:
            depth -= 1
            if depth == 0 and includes_in_block:
                insertion = row + 1
        elif directive == "include":
            operand = INCLUDE_OPERAND.match(source, token.end())
            operand_lines = 0
            if operand:
                headers.add(operand.group(1) or operand.group(2))
                operand_lines = source.count("\n", token.end(), operand.end())
            if depth:
                includes_in_block = True
                insertion = outer_open
            else:
                insertion = row + operand_lines + 1
        elif token.group("block") and depth == 0 and insertion == row + 1:
            insertion += token.group().count("\n")
    return IncludeScan(frozenset(headers), insertion)
