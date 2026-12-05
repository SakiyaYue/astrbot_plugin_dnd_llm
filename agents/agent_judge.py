from astrbot.api import ToolSet
from astrbot.api.event import AstrMessageEvent
from astrbot.api.star import Context

from ..tools.tools_rule import RollTool

AGENT_JUDGE_PROMPT = "你是龙与地下城游戏中的规则引擎"


async def agent_judge(context: Context, event: AstrMessageEvent, text: str) -> str:
    """Run the rule-engine agent for one player action."""
    prov_id = await context.get_current_chat_provider_id(event.unified_msg_origin)
    response = await context.tool_loop_agent(
        event=event,
        chat_provider_id=prov_id,
        prompt=text,
        system_prompt=AGENT_JUDGE_PROMPT,
        tools=ToolSet([RollTool()]),
        max_steps=10,
    )
    return response.completion_text
