from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Literal, NamedTuple

from ..engine.dice import roll_dice_text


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


@dataclass(frozen=True)
class TurnResult:
    """The outcome of one DND turn."""

    kind: Literal["quit", "roll", "action", "empty"]
    reply: str | None = None


async def run_dnd_turn(
    text: str,
    *,
    resolve_action: Callable[[str], Awaitable[str]],
    narrate: Callable[[str, str], Awaitable[str]],
) -> TurnResult:
    """Run one DND turn and return the reply to send, if any."""
    parsed = parse_input(text)

    if parsed.kind == "quit":
        return TurnResult("quit")
    if parsed.kind == "empty":
        return TurnResult("empty")
    if parsed.kind == "roll":
        if parsed.value:
            reply = roll_dice_text(parsed.value, "/dnd roll 2d6+3")
        else:
            reply = "用法: /dnd roll 2d6+3"
        return TurnResult("roll", reply)

    rule_result = await resolve_action(parsed.value)
    narration = await narrate(parsed.value, rule_result)
    return TurnResult("action", narration)
