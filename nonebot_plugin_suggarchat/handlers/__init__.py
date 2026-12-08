"""handlers 包统一导出

精简后仅保留聊天消息入口，命令/通知类处理器已移除，
由 matcher_manager 的数据驱动路由表注册。
"""

from .chat import entry as chat

__all__ = ["chat"]
