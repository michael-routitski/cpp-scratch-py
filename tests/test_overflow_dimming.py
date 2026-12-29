"""Regression tests for syntax-preserving overflow tones and numbered gutters."""

import unittest

from application.screen import numbered_rows
from application.viewport import fade_overflow, overflow_level
from config.settings import OVERFLOW_DIM_SOFT, OVERFLOW_DIM_STRONG, Style
from terminal_kernel.types import Span


class OverflowDimmingTests(unittest.TestCase):
    def test_overflow_keeps_every_span_color_and_assigns_two_levels(self):
        rows = (
            (Span("%rax", Style.DIRECTIVE), Span(" # comment", Style.COMMENT)),
            (Span("mov", Style.CONTENT), Span(" $1", Style.PARENTHESIS)),
            (Span("main:", Style.BRACE), Span(";", Style.SEMICOLON)),
        )
        faded = fade_overflow(rows, 0, 5)
        self.assertEqual(tuple(span.style for span in faded[-2]), (Style.CONTENT, Style.PARENTHESIS))
        self.assertEqual(tuple(span.dim for span in faded[-2]), (OVERFLOW_DIM_SOFT, OVERFLOW_DIM_SOFT))
        self.assertEqual(tuple(span.style for span in faded[-1]), (Style.BRACE, Style.SEMICOLON))
        self.assertEqual(tuple(span.dim for span in faded[-1]), (OVERFLOW_DIM_STRONG, OVERFLOW_DIM_STRONG))

    def test_gutter_uses_the_same_edge_levels_as_the_body(self):
        rows = ((Span("first", Style.CONTENT),), (Span("last", Style.DIRECTIVE),))
        numbered = tuple(numbered_rows(rows, 0, 5, 4, True))
        self.assertEqual(numbered[0][0].dim, OVERFLOW_DIM_SOFT)
        self.assertEqual(numbered[1][0].dim, OVERFLOW_DIM_STRONG)
        self.assertEqual(overflow_level(0, 2, 0, 5), OVERFLOW_DIM_SOFT)
        self.assertEqual(overflow_level(1, 2, 0, 5), OVERFLOW_DIM_STRONG)


if __name__ == "__main__":
    unittest.main()
