from astrbot.api import FunctionTool
from astrbot.core.agent.run_context import ContextWrapper
from astrbot.core.astr_agent_context import AstrAgentContext
from pydantic import Field
from pydantic.dataclasses import dataclass

from ..engine.dice import roll_dice_text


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
        return roll_dice_text(kwargs["dice"])
