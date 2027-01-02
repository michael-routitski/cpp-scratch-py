"""Handle terminal control modes and complete input escape sequences."""

import re
import sys

END_MARKER = "\x1b[201~"
MODIFIED_ARROW_ACTIONS = {
    (4, "A"): "resize_alt_up", (4, "B"): "resize_alt_down",
    (4, "C"): "resize_alt_right", (4, "D"): "resize_alt_left",
    (6, "A"): "resize_ctrl_up", (6, "B"): "resize_ctrl_down",
    (6, "C"): "resize_ctrl_right", (6, "D"): "resize_ctrl_left",
}


def set_bracketed_paste(enabled: bool) -> None:
    sequence = "\x1b[?2004h" if enabled else "\x1b[?2004l"
    try:
        sys.stdout.write(sequence)
        sys.stdout.flush()
    except OSError:
        pass


def read_bracketed_paste(read_input) -> str:
    """Read text from the callback without returning a partial paste."""
    content = []
    pending = ""
    while True:
        value = read_input()
        if value is None:
            continue
        pending += value if isinstance(value, str) else str(value)
        if pending.endswith(END_MARKER):
            content.append(pending[:-len(END_MARKER)])
            return "".join(content)
        while pending and not END_MARKER.startswith(pending):
            content.append(pending[0])
            pending = pending[1:]


def decode_modified_arrow(suffix: str) -> str | None:
    """Decode CSI arrow variants whose modifier parameter is not in terminfo."""
    match = re.fullmatch(r"\[\d+;([0-9]+)(?:[;:]\d+)?([ABCD])", suffix)
    if match is None:
        return None
    return MODIFIED_ARROW_ACTIONS.get((int(match.group(1)), match.group(2)))


def is_modified_arrow_prefix(suffix: str) -> bool:
    """Keep reading a CSI sequence while its modifier parameters are incomplete."""
    return re.fullmatch(r"\[\d+(?:[;:]\d*)*", suffix) is not None
