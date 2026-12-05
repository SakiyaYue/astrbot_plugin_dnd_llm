# DND_Agent

English | [简体中文](./README.md)

> [!WARNING]
> This project is still a work in progress. Only the basic session-control and dice-rolling loop is implemented, and it cannot run a complete game yet.

An AI Dungeon Master plugin for [AstrBot](https://github.com/AstrBotDevs/AstrBot). The current version provides the basic D&D session loop: session control, a dice tool, a custom rule-engine agent, and narration generation.

## Status

| Feature | Status |
| --- | --- |
| `/dnd start` / `/dnd quit` session control | ✅ Implemented |
| `/dnd roll` dice expressions and formatted results | ✅ Implemented |
| Natural-language actions handled by a custom agent | ✅ Implemented |
| Agent calls the `roll` tool when needed | ✅ Implemented |
| Action understanding and narration via `llm_generate` | ✅ Implemented |
| Character sheets, world state, combat flow, persistence | 🚧 Planned |

## Requirements

- AstrBot: developed and verified on **4.29.0**; other versions are untested.
- Python: `>=3.12,<3.13`.
- Model: tool calling (function calling) support is required, because DND actions are processed by a custom agent.

## Installation

Option 1: install from the repository URL on the AstrBot WebUI plugin page.

Option 2: clone the repository into the AstrBot plugins directory:

```bash
cd AstrBot/data/plugins
git clone https://github.com/SakiyaYue/astrbot_plugin_dnd_llm
```

Restart AstrBot or reload the plugin in the WebUI. If dependencies are not installed automatically:

```bash
pip install -r requirements.txt
```

## Usage

1. Configure a chat model with tool-calling support in the WebUI.
2. Send `/dnd start` in a private chat. In group chats, mention the bot or use the wake prefix first. After the session starts, no further mention is required.
3. Send a natural-language action, such as "I push the table aside and inspect the crack in the wall", or roll directly with `/dnd roll 2d6+3`.
4. Send `/dnd quit` to end the session.

### Commands

| Command | Inside a session | Outside a session |
| --- | --- | --- |
| `/dnd start` | — | Starts session control and enters the DND game loop |
| `/dnd roll <expression>` | Rolls dice and returns the formatted result | Asks the user to run `/dnd start` first |
| `/dnd quit` | Ends the session | Reports that no session is active |

Sending `/dnd` alone makes AstrBot print the command-group tree.

### Session behavior

- The session timeout is 300 seconds and is reset by each handled input.
- On timeout the session ends automatically with "DND 会话已超时，自动退出。"
- All messages inside a session are intercepted by session control, so `/dnd quit` is recognized directly by the game loop.
- Non-command input is processed in two stages:
  1. `agent_judge` calls `tool_loop_agent()` with the system prompt "你是龙与地下城游戏中的规则引擎" and the `roll` tool, so the agent decides whether a roll is needed.
  2. `agent_narrate` calls `llm_generate()` under a Dungeon Master persona to understand the action and generate the narration sent back to the player.

## Dice expressions

Format: `<count>d<sides>[kh|kl<keep_count>][+/-<modifier>]`

| Example | Meaning |
| --- | --- |
| `1d20` | Roll one twenty-sided die |
| `2d6+3` | Roll two six-sided dice and add 3 |
| `4d6kh3` | Roll four six-sided dice and keep the highest three |
| `5d10kl2+1` | Roll five ten-sided dice, keep the lowest two, and add 1 |

Limits:

- Dice count must be between 1 and 100.
- Supported sides: 4, 6, 8, 10, 12, 20, and 100.
- Keep count must be between 1 and the number of dice rolled.
- Invalid expressions, sides, or keep counts return a clear error message.

## Project layout

| Path | Description |
| --- | --- |
| `main.py` | Plugin entry, command group, and session control |
| `agents/agent_judge.py` | Rule-engine agent (`tool_loop_agent` with the `roll` tool) |
| `agents/agent_narrate.py` | Narration agent (`llm_generate`) |
| `tools/tools_rule.py` | The `roll` tool used by the rule-engine agent |
| `core/orchestrator.py` | DND session input parsing and per-turn orchestration (quit / roll / action / empty) |
| `engine/dice.py` | Dice parsing, rolling, and result formatting |
| `model/model_dice.py` | Pydantic models for dice input and results |
| `test/` | Unit tests for dice, formatting, and input parsing |

## Development and testing

```bash
uv run pytest test -q
uv run ruff check .
```

Or use the project virtual environment:

```bash
.venv/Scripts/python.exe -m pytest test -q
.venv/Scripts/ruff.exe check main.py core engine test
```

## Known limitations

- The rule-engine and narrator prompts are temporary and will be iterated.
- No character sheets, world state, combat flow, or persistence yet.
- Sessions live in memory and are lost when AstrBot restarts.
- Only one session waiter is maintained per chat at a time.

## License

This project is licensed under the [GNU Affero General Public License v3.0](./LICENSE).
