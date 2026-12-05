"""Parse, roll, and format D&D dice expressions.

Pipeline: expression text -> DiceRequest -> DiceResult -> display text.
"""

import random
import re
from collections.abc import Mapping
from typing import Literal, cast

from pydantic import ValidationError

from ..model.model_dice import DiceRequest, DiceResult

DICE_EXPRESSION_PATTERN = re.compile(
    r"^(?P<count>[1-9]\d*)"
    r"d"
    r"(?P<sides>[1-9]\d*)"
    r"(?:(?P<keep>kh|kl)(?P<keep_count>[1-9]\d*))?"
    r"(?:(?P<sign>[+-])(?P<modifier>\d+))?$"
)


def roll_dice_values(count: int, sides: int) -> list[int]:
    """Return `count` random values in the inclusive range 1..sides.

    No validation is performed; callers must pass a validated request.
    """
    return [random.randint(1, sides) for _ in range(count)]


def parse_dice_expression(expression: str) -> DiceRequest:
    """Parse expression text into a validated `DiceRequest`.

    Raises:
        ValueError: The expression does not match the dice syntax.
        pydantic.ValidationError: The expression is syntactically valid but
            uses an unsupported count, sides, or keep value.
    """
    m = DICE_EXPRESSION_PATTERN.match(expression.strip())
    if not m:
        raise ValueError(f"无效的骰子表达式: {expression}")

    modifier = int(m.group("modifier") or 0)
    if m.group("sign") == "-":
        modifier = -modifier

    return DiceRequest(
        count=int(m.group("count")),
        sides=int(m.group("sides")),
        keep=cast(Literal["kh", "kl"] | None, m.group("keep")),
        keep_count=int(m.group("keep_count")) if m.group("keep_count") else None,
        modifier=modifier,
    )


def roll_dice_request(data: DiceRequest | Mapping[str, object]) -> DiceResult:
    """Roll a dice request and apply keep-highest/lowest and modifiers.

    A raw mapping is validated into `DiceRequest` first.
    """
    request = DiceRequest.model_validate(data)

    values = roll_dice_values(request.count, request.sides)

    kept = values
    if request.keep == "kh":
        kept = sorted(values, reverse=True)[: request.keep_count]
    elif request.keep == "kl":
        kept = sorted(values)[: request.keep_count]

    return DiceResult(
        rolls=values,
        kept=kept,
        modifier=request.modifier,
        result=sum(kept) + request.modifier,
    )


def format_dice_result(expression: str, result: DiceResult) -> str:
    """Render a roll result as `<expression>: <terms> = <total>`.

    Discarded rolls are shown in brackets when keep rules apply.
    """
    if result.kept != result.rolls:
        rolls = ", ".join(str(r) for r in result.rolls)
        terms = f"[{rolls}] → " + " + ".join(str(r) for r in result.kept)
    else:
        terms = " + ".join(str(r) for r in result.kept)

    if result.modifier > 0:
        terms += f" + {result.modifier}"
    elif result.modifier < 0:
        terms += f" - {-result.modifier}"

    return f"{expression}: {terms} = {result.result}"


def roll_dice_text(expression: str, example: str = "2d6+3") -> str:
    """Parse, roll, and format one expression as user-facing text.

    Returns an error message instead of raising when the expression is invalid.
    """
    try:
        request = parse_dice_expression(expression)
        result = roll_dice_request(request)
    except ValidationError as e:
        message = "; ".join(
            err["msg"].removeprefix("Value error, ") for err in e.errors()
        )
        return f"投掷失败: {message}，示例: {example}"
    except ValueError as e:
        return f"投掷失败: {e}，示例: {example}"
    return format_dice_result(expression, result)
