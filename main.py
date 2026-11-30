from astrbot.api import logger
from astrbot.api.event import AstrMessageEvent, filter
from astrbot.api.star import Context, Star, register
from astrbot.api.util import SessionController, session_waiter
from pydantic import ValidationError

from .engine.dice import dice_parse, dice_tool
from .model.model_dice import DiceResult

# Seconds the DND session stays alive without new input.
DND_SESSION_TIMEOUT = 300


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


@register("DND_LLM", "SakiyaYue", "一个简单的 Hello World 插件", "0.1.0")
class MyPlugin(Star):
    def __init__(self, context: Context):
        super().__init__(context)

    async def initialize(self):
        """Optional async plugin initialization method, called automatically after the plugin class is instantiated."""

    # Command registration decorator. The command name is helloworld. Once registered, sending `/helloworld` triggers this command and replies `Hello, {user_name}!`
    @filter.command("helloworld")
    async def helloworld(self, event: AstrMessageEvent):
        """This is a hello world command""" # Description of this handler, parsed to help users understand the plugin. Recommended to fill in.
        user_name = event.get_sender_name()
        message_str = event.message_str # The plain-text message string sent by the user
        message_chain = event.get_messages() # The message chain of the messages sent by the user # from astrbot.api.message_components import *
        logger.info(message_chain)
        yield event.plain_result(f"Hello, {user_name}, 你发了 {message_str}!") # Send a plain-text message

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

            # TODO: Hand the player's action to the DND game engine.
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
