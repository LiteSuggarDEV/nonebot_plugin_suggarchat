"""聊天插件匹配器管理模块

精简后只剩一条路由：收到消息 -> 交给聊天入口。
原数据驱动的 MATCHERS 路由表随命令/通知处理器一并移除，
保留 MatcherSpec 结构是为了后续按需加回时不必重写注册逻辑。
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Literal

from nonebot import MatcherGroup
from nonebot.permission import Permission
from nonebot.rule import Rule
from nonebot.typing import T_PermissionChecker

from .check_rule import is_bot_enabled, should_respond_with_usage_check
from .handlers import chat

# 创建基础匹配器组，所有匹配器都需满足is_bot_enabled规则
base_matcher = MatcherGroup(rule=is_bot_enabled)


@dataclass(frozen=True)
class MatcherSpec:
    """匹配器注册规格（数据驱动路由表条目）

    字段为 None 时不传入 NoneBot，使用框架默认值。
    """

    handler: Callable[..., Any]
    kind: Literal["command", "message", "notice"] = "command"
    group: MatcherGroup | None = None
    # command 专用
    command: str | None = None
    aliases: set[str] | None = None
    force_whitespace: bool | None = None
    # 通用
    priority: int | None = None
    block: bool | None = None
    permission: Permission | T_PermissionChecker | None = None
    rule: Rule | None = None


MATCHERS: list[MatcherSpec] = [
    # ---- 消息事件：处理聊天消息 ----
    MatcherSpec(
        kind="message",
        handler=chat,
        block=False,
        priority=11,
        rule=Rule(should_respond_with_usage_check, is_bot_enabled),
    ),
]


def _register(spec: MatcherSpec) -> None:
    """按规格注册单个匹配器"""
    group = spec.group or base_matcher
    kwargs: dict[str, Any] = {}
    if spec.priority is not None:
        kwargs["priority"] = spec.priority
    if spec.block is not None:
        kwargs["block"] = spec.block
    if spec.permission is not None:
        kwargs["permission"] = spec.permission

    if spec.kind == "notice":
        matcher = group.on_notice(**kwargs)
    elif spec.kind == "message":
        if spec.rule is not None:
            kwargs["rule"] = spec.rule
        matcher = group.on_message(**kwargs)
    else:
        assert spec.command is not None, "command 类匹配器必须提供 command"
        if spec.aliases is not None:
            kwargs["aliases"] = spec.aliases
        # 仅当显式指定时才传入，避免 False 覆盖 NoneBot 默认的 None
        if spec.force_whitespace is not None:
            kwargs["force_whitespace"] = spec.force_whitespace
        matcher = group.on_command(spec.command, **kwargs)
    matcher.append_handler(spec.handler)


for _spec in MATCHERS:
    _register(_spec)
