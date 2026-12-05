from astrbot.api.event import AstrMessageEvent
from astrbot.api.star import Context

AGENT_NARRATE_PROMPT = "你是龙与地下城游戏的主持人。"


async def agent_narrate(
    context: Context,
    event: AstrMessageEvent,
    text: str,
    rule_result: str,
) -> str:
    """Generate the player-facing narration for one action."""
    prov_id = await context.get_current_chat_provider_id(event.unified_msg_origin)
    response = await context.llm_generate(
        chat_provider_id=prov_id,
        system_prompt=AGENT_NARRATE_PROMPT,
        prompt=(
            f"玩家行动：{text}\n"
            f"规则引擎结果：{rule_result}\n"
            "请理解玩家的行动，并用第二人称中文简要叙述结果。"
        ),
    )
    return response.completion_text
