import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from astrbot_plugin_dnd_llm.core.orchestrator import parse_input


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("", ("empty", "")),
        ("   ", ("empty", "")),
        ("/", ("empty", "")),
        ("/dnd quit", ("quit", "")),
        ("dnd quit", ("quit", "")),
        ("  /dnd   quit  ", ("quit", "")),
        ("/dnd roll 2d6+3", ("roll", "2d6+3")),
        ("dnd roll 1d20", ("roll", "1d20")),
        ("/dnd roll", ("roll", "")),
        ("/dnd   roll   4d6kh3", ("roll", "4d6kh3")),
        ("dnd rolling", ("action", "dnd rolling")),
        ("我攻击哥布林", ("action", "我攻击哥布林")),
        ("  hello  ", ("action", "hello")),
    ],
)
def test_parse_input(text, expected):
    assert parse_input(text) == expected
