"""Coordinate one in-app clipboard with an injected terminal clipboard."""


class Clipboard:
    def __init__(self, terminal):
        self.terminal = terminal
        self.text: str | None = None

    @property
    def can_paste(self) -> bool:
        return self.text is not None or getattr(
            self.terminal, "can_paste_from_clipboard", False,
        ) is True

    def copy(self, text: str) -> None:
        self.text = text
        writer = getattr(self.terminal, "copy_to_clipboard", None)
        if callable(writer):
            writer(text)

    def paste(self) -> str | None:
        reader = getattr(self.terminal, "paste_from_clipboard", None)
        if callable(reader):
            external_text = reader()
            if isinstance(external_text, str):
                self.text = external_text
                return external_text
        return self.text
