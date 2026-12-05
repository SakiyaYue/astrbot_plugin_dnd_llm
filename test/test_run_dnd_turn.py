import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from astrbot_plugin_dnd_llm.core.orchestrator import run_dnd_turn


async def _unexpected(*args):
    raise AssertionError("LLM callbacks must not be called")


@pytest.mark.asyncio
async def test_run_dnd_turn_quit():
    result = await run_dnd_turn(
        "/dnd quit",
        resolve_action=_unexpected,
        narrate=_unexpected,
    )
    assert result.kind == "quit"
    assert result.reply is None


@pytest.mark.asyncio
async def test_run_dnd_turn_empty():
    result = await run_dnd_turn(
        "   ",
        resolve_action=_unexpected,
        narrate=_unexpected,
    )
    assert result.kind == "empty"
    assert result.reply is None


@pytest.mark.asyncio
async def test_run_dnd_turn_roll(monkeypatch):
    monkeypatch.setattr(
        "astrbot_plugin_dnd_llm.engine.dice.roll_dice_values", lambda count, sides: [3, 5]
    )
    result = await run_dnd_turn(
        "dnd roll 2d6+3",
        resolve_action=_unexpected,
        narrate=_unexpected,
    )
    assert result.kind == "roll"
    assert result.reply == "2d6+3: 3 + 5 + 3 = 11"


@pytest.mark.asyncio
async def test_run_dnd_turn_roll_without_expression():
    result = await run_dnd_turn(
        "/dnd roll",
        resolve_action=_unexpected,
        narrate=_unexpected,
    )
    assert result.kind == "roll"
    assert result.reply == "用法: /dnd roll 2d6+3"


@pytest.mark.asyncio
async def test_run_dnd_turn_action():
    calls = []

    async def resolve_action(text):
        calls.append(("resolve", text))
        return "rule-result"

    async def narrate(text, rule_result):
        calls.append(("narrate", text, rule_result))
        return "narration"

    result = await run_dnd_turn(
        "  我攻击哥布林  ",
        resolve_action=resolve_action,
        narrate=narrate,
    )
    assert result.kind == "action"
    assert result.reply == "narration"
    assert calls == [
        ("resolve", "我攻击哥布林"),
        ("narrate", "我攻击哥布林", "rule-result"),
    ]
