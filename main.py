from functools import partial

from astrbot.api.event import AstrMessageEvent, filter
from astrbot.api.star import Context, Star, register
from astrbot.api.util import SessionController, session_waiter

from .agents.agent_judge import agent_judge
from .agents.agent_narrate import agent_narrate
from .core.orchestrator import run_dnd_turn

# Seconds the DND session stays alive without new input.
DND_SESSION_TIMEOUT = 300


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
            result = await run_dnd_turn(
                event.message_str,
                resolve_action=partial(agent_judge, self.context, event),
                narrate=partial(agent_narrate, self.context, event),
            )

            if result.kind == "quit":
                await event.send(event.plain_result("DND 会话已结束。"))
                controller.stop()
                return

            if result.kind == "empty":
                return

            if result.reply is not None:
                await event.send(event.plain_result(result.reply))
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
