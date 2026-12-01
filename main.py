from astrbot.api import FunctionTool, ToolSet
from astrbot.api.event import AstrMessageEvent, filter
from astrbot.api.star import Context, Star, register
from astrbot.api.util import SessionController, session_waiter
from astrbot.core.agent.run_context import ContextWrapper
from astrbot.core.astr_agent_context import AstrAgentContext
from pydantic import Field
from pydantic.dataclasses import dataclass

from .core.orchestrator import parse_input
from .engine.dice import roll_text

# Seconds the DND session stays alive without new input.
DND_SESSION_TIMEOUT = 300

DND_RULE_PROMPT = "你是龙与地下城游戏中的规则引擎"
DND_NARRATOR_PROMPT = "你是龙与地下城游戏的主持人。"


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
        return roll_text(kwargs["dice"], "2d6+3")


@register("DND_LLM", "SakiyaYue", "一个简单的龙与地下城游戏插件", "0.1.0")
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
            parsed = parse_input(event.message_str)

            if parsed.kind == "quit":
                await event.send(event.plain_result("DND 会话已结束。"))
                controller.stop()
                return

            if parsed.kind == "roll":
                if parsed.value:
                    reply = roll_text(parsed.value, "/dnd roll 2d6+3")
                else:
                    reply = "用法: /dnd roll 2d6+3"
                await event.send(event.plain_result(reply))
                controller.keep(timeout=DND_SESSION_TIMEOUT, reset_timeout=True)
                return

            if parsed.kind == "empty":
                return

            text = parsed.value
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
