"""Token 用量统计与持久化（全局）

- usage 缺失时用 tokenizer 估算 prompt/completion tokens
- 汇总后写入全局 InsightsModel
"""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from amrita_core import UniResponseUsage, debug_log, text_generator
from amrita_core.tokenizer import hybrid_token_count
from amrita_core.utils import gather_usage
from nonebot_plugin_amrita.database import InsightsModel

from ...config import config_manager
from ...utils.libchat import add_usage

if TYPE_CHECKING:
    from amrita_core.chatmanager import ChatObject as CoreChatObject
    from nonebot.adapters.onebot.v11 import MessageEvent

__all__ = ["record_usage"]


async def _estimate_usage(chat: CoreChatObject) -> UniResponseUsage:
    """响应未携带 usage 时，用 tokenizer 估算 prompt/completion tokens"""
    assert chat._di_working.context_wrap is not None
    response = chat._di_resp.response
    assert response is not None
    resp: str = response.content
    usg_prompt: int = 0
    for i in text_generator(chat._di_working.context_wrap.unwrap(), full_message=True):
        usg_prompt += await asyncio.to_thread(
            hybrid_token_count, i, tokenizer_type="jieba"
        )
    usg_gen = await asyncio.to_thread(hybrid_token_count, resp, tokenizer_type="jieba")
    return UniResponseUsage(
        prompt_tokens=usg_prompt,
        completion_tokens=usg_gen,
        total_tokens=usg_prompt + usg_gen,
    )


async def record_usage(chat: CoreChatObject, event: MessageEvent) -> None:
    """统计本次对话 token 用量并写入全局洞察"""
    del event
    if chat._di_resp.response is None:
        return

    expire_days = config_manager.config.usage_limit.global_insights_expire_days
    insights = await InsightsModel.get(expire_days=expire_days)
    debug_log(f"获取洞察数据完成，使用计数: {insights.usage_count}")
    assert chat._di_working.context_wrap is not None

    usg = chat._di_resp.response.usage
    if usg is None:
        usg = await _estimate_usage(chat)

    usage = gather_usage(usg, chat._di_resp.extra_usage)
    add_usage(insights, usage)
    await insights.save(expire_days=expire_days)
    debug_log(f"更新全局统计完成，使用计数: {insights.usage_count}")
