from typing import Literal, NamedTuple


class ParsedInput(NamedTuple):
    """A classified DND session input."""

    kind: Literal["quit", "roll", "action", "empty"]
    value: str = ""


def parse_input(text: str) -> ParsedInput:
    """Classify session input as quit, roll, action, or empty."""
    stripped = text.strip()
    command_text = " ".join(stripped.split()).removeprefix("/").strip()

    if not command_text:
        return ParsedInput("empty")
    if command_text == "dnd quit":
        return ParsedInput("quit")
    if command_text == "dnd roll":
        return ParsedInput("roll")
    if command_text.startswith("dnd roll "):
        return ParsedInput("roll", command_text[len("dnd roll") :].strip())
    return ParsedInput("action", stripped)
