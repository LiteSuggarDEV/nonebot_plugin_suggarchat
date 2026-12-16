"""全局用量统计与额度校验"""

from __future__ import annotations

from amrita_core import UniResponseUsage
from nonebot.adapters.onebot.v11 import Event
from nonebot_plugin_amrita.database import InsightsModel

from ..config import config_manager

__all__ = ["add_usage", "usage_enough"]


def add_usage(insights: InsightsModel, usage: UniResponseUsage[int] | None) -> None:
    """累加全局 token 用量与调用次数"""
    if usage:
        insights.token_output += usage.completion_tokens
        insights.token_input += usage.prompt_tokens
    insights.usage_count += 1


async def usage_enough(event: Event) -> bool:
    """全局每日总额度是否还有余量（按 InsightsModel 的当天记录判断）"""
    cfg = config_manager.config.usage_limit
    if not cfg.enable_usage_limit:
        return True

    from ..check_rule import is_bot_admin

    if await is_bot_admin(event):
        return True

    insights = await InsightsModel.get(expire_days=cfg.global_insights_expire_days)
    if cfg.total_daily_limit != -1 and insights.usage_count >= cfg.total_daily_limit:
        return False
    if cfg.total_daily_token_limit != -1 and (
        insights.token_input + insights.token_output >= cfg.total_daily_token_limit
    ):
        return False
    return True
