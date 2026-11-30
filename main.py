from astrbot.api import FunctionTool, ToolSet
from astrbot.api.event import AstrMessageEvent, filter
from astrbot.api.star import Context, Star, register
from astrbot.api.util import SessionController, session_waiter
from astrbot.core.agent.run_context import ContextWrapper
from astrbot.core.astr_agent_context import AstrAgentContext
from pydantic import Field, ValidationError
from pydantic.dataclasses import dataclass

from .engine.dice import dice_parse, dice_tool
from .model.model_dice import DiceResult

# Seconds the DND session stays alive without new input.
DND_SESSION_TIMEOUT = 300

DND_RULE_PROMPT = "你是龙与地下城游戏中的规则引擎"
DND_NARRATOR_PROMPT = "你是龙与地下城游戏的主持人。"


def _format_roll(expression: str, result: DiceResult) -> str:
    """Format a roll result as a readable calculation expression."""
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


def _roll_text(expression: str, example: str) -> str:
    """Roll a dice expression and return a formatted result or an error message."""
    try:
        result = dice_tool(dice_parse(expression))
    except ValidationError as e:
        message = "; ".join(
            err["msg"].removeprefix("Value error, ") for err in e.errors()
        )
        return f"投掷失败: {message}，示例: {example}"
    except ValueError as e:
        return f"投掷失败: {e}，示例: {example}"
    return _format_roll(expression, result)


@dataclass
class RollTool(FunctionTool[AstrAgentContext]):
    """Tool that rolls DND dice for the rule engine agent."""

    name: str = "roll"
    description: str = (
        "Roll Dungeons & Dragons dice and return the individual rolls and total."
    )
    parameters: dict = Field(
        default_factory=lambda: {
            "type": "object",
            "properties": {
                "dice": {
                    "type": "string",
                    "description": "Dice expression such as 2d6+3, 1d20, or 4d6kh3.",
                },
            },
            "required": ["dice"],
        }
    )

    async def call(self, context: ContextWrapper[AstrAgentContext], **kwargs) -> str:
        return _roll_text(kwargs["dice"], "2d6+3")


@register("DND_LLM", "SakiyaYue", "一个简单的 Hello World 插件", "0.1.0")
class MyPlugin(Star):
    def __init__(self, context: Context):
        super().__init__(context)

    async def initialize(self):
        """Optional async plugin initialization method, called automatically after the plugin class is instantiated."""

    # DND command group: `/dnd start`, `/dnd roll`, and `/dnd quit`
    @filter.command_group("dnd")
    def dnd(self):
        pass

    @dnd.command("start")
    async def dnd_start(self, event: AstrMessageEvent):
        """Start a DND session and run the game loop until `/dnd quit`."""
        yield event.plain_result(
            "DND 会话已开始。发送 /dnd roll 2d6+3 掷骰，发送 /dnd quit 退出。"
        )

        @session_waiter(timeout=DND_SESSION_TIMEOUT)
        async def dnd_game_loop(
            controller: SessionController, event: AstrMessageEvent
        ):
            """Handle one player input in the DND game loop."""
            text = event.message_str.strip()
            command_text = " ".join(text.split()).removeprefix("/")

            if command_text == "dnd quit":
                await event.send(event.plain_result("DND 会话已结束。"))
                controller.stop()
                return

            if command_text == "dnd roll" or command_text.startswith("dnd roll "):
                expression = command_text[len("dnd roll") :].strip()
                if expression:
                    reply = _roll_text(expression, "/dnd roll 2d6+3")
                else:
                    reply = "用法: /dnd roll 2d6+3"
                await event.send(event.plain_result(reply))
                controller.keep(timeout=DND_SESSION_TIMEOUT, reset_timeout=True)
                return

            if not text:
                return

            prov_id = await self.context.get_current_chat_provider_id(
                event.unified_msg_origin
            )
            rule_response = await self.context.tool_loop_agent(
                event=event,
                chat_provider_id=prov_id,
                prompt=text,
                system_prompt=DND_RULE_PROMPT,
                tools=ToolSet([RollTool()]),
                max_steps=10,
            )
            narration = await self.context.llm_generate(
                chat_provider_id=prov_id,
                system_prompt=DND_NARRATOR_PROMPT,
                prompt=(
                    f"玩家行动：{text}\n"
                    f"规则引擎结果：{rule_response.completion_text}\n"
                    "请理解玩家的行动，并用第二人称中文简要叙述结果。"
                ),
            )
            await event.send(event.plain_result(narration.completion_text))
            controller.keep(timeout=DND_SESSION_TIMEOUT, reset_timeout=True)

        try:
            await dnd_game_loop(event)
        except TimeoutError:
            yield event.plain_result("DND 会话已超时，自动退出。")

    @dnd.command("roll")
    async def dnd_roll(self, event: AstrMessageEvent, dice: str = ""):
        """Roll dice inside an active DND session."""
        yield event.plain_result("请先发送 /dnd start 进入 DND 会话。")

    @dnd.command("quit")
    async def dnd_quit(self, event: AstrMessageEvent):
        """Report that no DND session is active; `/dnd quit` ends an active one."""
        yield event.plain_result("当前没有进行中的 DND 会话。")

    async def terminate(self):
        """Optional async plugin teardown method, called when the plugin is unloaded or disabled."""
