import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from astrbot_plugin_dnd_llm.engine.dice import (
    format_dice_result,
    parse_dice_expression,
    roll_dice_request,
    roll_dice_text,
    roll_dice_values,
)
from astrbot_plugin_dnd_llm.model.model_dice import DiceRequest, DiceResult

# ---------- roll_dice_values ----------


def test_roll_dice_values_count_and_range():
    rolls = roll_dice_values(5, 6)
    assert len(rolls) == 5
    assert all(1 <= r <= 6 for r in rolls)


def test_roll_dice_values_single_die():
    rolls = roll_dice_values(1, 20)
    assert len(rolls) == 1
    assert 1 <= rolls[0] <= 20


# ---------- parse_dice_expression ----------


def test_parse_dice_expression_plain():
    data = parse_dice_expression("2d6")
    assert data.model_dump() == {
        "count": 2,
        "sides": 6,
        "keep": None,
        "keep_count": None,
        "modifier": 0,
    }


def test_parse_dice_expression_positive_modifier():
    data = parse_dice_expression("4d8+3")
    assert data.count == 4
    assert data.sides == 8
    assert data.modifier == 3


def test_parse_dice_expression_negative_modifier():
    data = parse_dice_expression("1d20-5")
    assert data.modifier == -5


def test_parse_dice_expression_keep_high():
    data = parse_dice_expression("4d6kh3")
    assert data.keep == "kh"
    assert data.keep_count == 3


def test_parse_dice_expression_keep_low_with_modifier():
    data = parse_dice_expression("5d10kl2+1")
    assert data.keep == "kl"
    assert data.keep_count == 2
    assert data.modifier == 1


def test_parse_dice_expression_strips_whitespace():
    data = parse_dice_expression("  3d12  ")
    assert data.count == 3
    assert data.sides == 12


@pytest.mark.parametrize(
    "bad",
    ["", "d20", "2d", "0d6", "2d0", "2d6+", "2d6kh", "2d6kh0", "abc", "2d6*2", "1d7"],
)
def test_parse_dice_expression_invalid(bad):
    with pytest.raises(ValueError):
        parse_dice_expression(bad)


# ---------- DiceRequest ----------


def _data(**kwargs):
    base = {"count": 1, "sides": 6, "keep": None, "keep_count": None, "modifier": 0}
    base.update(kwargs)
    return base


def test_dice_request_ok():
    data = DiceRequest(**_data(count=4, sides=20, keep="kh", keep_count=3))
    assert data.keep_count == 3


def test_dice_request_too_many():
    with pytest.raises(ValueError):
        DiceRequest(**_data(count=101))


def test_dice_request_unsupported_sides():
    with pytest.raises(ValueError):
        DiceRequest(**_data(sides=7))


def test_dice_request_keep_count_exceeds_count():
    with pytest.raises(ValueError):
        DiceRequest(**_data(count=2, keep="kh", keep_count=3))


def test_dice_request_keep_without_keep_count():
    with pytest.raises(ValueError):
        DiceRequest(**_data(count=2, keep="kl"))


# ---------- roll_dice_request ----------


def test_roll_dice_request_plain_result(monkeypatch):
    monkeypatch.setattr("astrbot_plugin_dnd_llm.engine.dice.roll_dice_values", lambda count, sides: [3, 5])
    out = roll_dice_request(_data(count=2, sides=6))
    assert out.rolls == [3, 5]
    assert out.kept == [3, 5]
    assert out.modifier == 0
    assert out.result == 8


def test_roll_dice_request_modifier(monkeypatch):
    monkeypatch.setattr("astrbot_plugin_dnd_llm.engine.dice.roll_dice_values", lambda count, sides: [10])
    out = roll_dice_request(_data(count=1, sides=20, modifier=-2))
    assert out.result == 8


def test_roll_dice_request_keep_high(monkeypatch):
    monkeypatch.setattr("astrbot_plugin_dnd_llm.engine.dice.roll_dice_values", lambda count, sides: [2, 6, 4])
    out = roll_dice_request(_data(count=3, sides=6, keep="kh", keep_count=2))
    assert out.rolls == [2, 6, 4]
    assert out.kept == [6, 4]
    assert out.result == 10


def test_roll_dice_request_keep_low(monkeypatch):
    monkeypatch.setattr("astrbot_plugin_dnd_llm.engine.dice.roll_dice_values", lambda count, sides: [2, 6, 4])
    out = roll_dice_request(_data(count=3, sides=6, keep="kl", keep_count=1, modifier=1))
    assert out.kept == [2]
    assert out.result == 3


def test_roll_dice_request_rejects_invalid():
    with pytest.raises(ValueError):
        roll_dice_request(_data(sides=5))


# ---------- format_dice_result ----------


def test_format_dice_result_plain():
    result = DiceResult(rolls=[3, 5], kept=[3, 5], modifier=0, result=8)
    assert format_dice_result("2d6", result) == "2d6: 3 + 5 = 8"


def test_format_dice_result_positive_modifier():
    result = DiceResult(rolls=[4], kept=[4], modifier=3, result=7)
    assert format_dice_result("1d6+3", result) == "1d6+3: 4 + 3 = 7"


def test_format_dice_result_negative_modifier():
    result = DiceResult(rolls=[10], kept=[10], modifier=-2, result=8)
    assert format_dice_result("1d20-2", result) == "1d20-2: 10 - 2 = 8"


def test_format_dice_result_kept_subset():
    result = DiceResult(rolls=[2, 6, 4], kept=[6, 4], modifier=0, result=10)
    assert format_dice_result("3d6kh2", result) == "3d6kh2: [2, 6, 4] → 6 + 4 = 10"


# ---------- roll_dice_text ----------


def test_roll_dice_text_plain(monkeypatch):
    monkeypatch.setattr(
        "astrbot_plugin_dnd_llm.engine.dice.roll_dice_values", lambda count, sides: [3, 5]
    )
    assert roll_dice_text("2d6+3", "/dnd roll 2d6+3") == "2d6+3: 3 + 5 + 3 = 11"


def test_roll_dice_text_keep_high(monkeypatch):
    monkeypatch.setattr(
        "astrbot_plugin_dnd_llm.engine.dice.roll_dice_values", lambda count, sides: [2, 6, 4]
    )
    assert roll_dice_text("3d6kh2", "x") == "3d6kh2: [2, 6, 4] → 6 + 4 = 10"


def test_roll_dice_text_invalid_sides():
    assert roll_dice_text("1d7", "x") == "投掷失败: 不支持的骰子面数，示例: x"


def test_roll_dice_text_invalid_expression():
    assert roll_dice_text("abc", "x") == "投掷失败: 无效的骰子表达式: abc，示例: x"
