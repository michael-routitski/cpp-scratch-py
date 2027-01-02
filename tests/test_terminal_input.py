"""Verify terminal-native bracketed paste is read as one complete event."""

import unittest
from unittest.mock import Mock

from terminal_kernel.terminal_posix import PosixTerminal
from terminal_kernel.types import Key


class BracketedPasteTests(unittest.TestCase):
    def test_multiline_code_is_returned_as_one_complete_event(self):
        payload = (
            "\tusing MaskT = detail::bucket_mask_t<NUM_BUCKETS>;\n"
            "\tconst uint8_t out_dec = log2_bucket<DUST_EXP, NUM_BUCKETS>(x);\n"
            "\tout_exp = DUST_EXP + (out_dec ? (out_dec - 1) : out_dec);\n"
            "\tout_rem = out_dec ? (x - (1ULL << (out_exp))) : x;\n"
            "\treturn static_cast<MaskT>(MaskT{1} << out_dec);"
        )
        window = Mock()
        window.get_wch.side_effect = list(f"\x1b[200~{payload}\x1b[201~")
        terminal = PosixTerminal(window, {})

        self.assertEqual(terminal.poll(), Key("paste_text", payload))


if __name__ == "__main__":
    unittest.main()
