"""事件总线模块 - 实现发布-订阅模式的事件驱动架构

提供异步事件分发机制，实现模块间松耦合通信。
支持事件订阅、发布、取消订阅等功能。

使用示例:
    >>> event_bus = EventBus()
    >>> 
    >>> @event_bus.on("face_detected")
    >>> async def on_face(data):
    ...     print(f"检测到人脸: {data}")
    >>> 
    >>> await event_bus.emit("face_detected", {"face_id": "user_001"})
"""

from typing import Callable, Dict, List, Any, Optional
from pyee.asyncio import AsyncIOEventEmitter
import logging
import asyncio
from datetime import datetime

logger = logging.getLogger(__name__)


class EventBus:
    """异步事件总线 - 实现发布-订阅模式
    
    特性:
    - 异步事件分发
    - 多订阅者支持
    - 事件历史记录
    - 错误处理
    
    Attributes:
        _emitter: pyee异步事件发射器
        _event_history: 事件历史记录列表
        _max_history: 最大历史记录数
    """
    
    def __init__(self, max_history: int = 100) -> None:
        """初始化事件总线
        
        Args:
            max_history: 最大事件历史记录数，默认100
        """
        self._emitter = AsyncIOEventEmitter()
        self._event_history: List[Dict[str, Any]] = []
        self._max_history = max_history
        
        logger.info(f"EventBus初始化完成，最大历史记录: {max_history}")
    
    def on(self, event_type: str, handler: Optional[Callable] = None) -> Callable:
        """订阅事件
        
        可以作为装饰器或直接调用使用
        
        Args:
            event_type: 事件类型字符串
            handler: 事件处理函数（可选，用于装饰器模式）
        
        Returns:
            装饰器函数或处理结果
        
        Example:
            # 装饰器模式
            @event_bus.on("face_detected")
            async def on_face(data):
                print(f"检测到人脸: {data}")
            
            # 直接调用模式
            event_bus.on("voice_input", handle_voice)
        """
        def decorator(handler_func: Callable) -> Callable:
            """装饰器内部函数"""
            self._emitter.on(event_type, handler_func)
            logger.debug(f"订阅事件: {event_type}")
            return handler_func
        
        if handler is not None:
            return decorator(handler)
        return decorator
    
    def once(self, event_type: str, handler: Callable) -> None:
        """订阅一次性事件
        
        事件触发后自动取消订阅
        
        Args:
            event_type: 事件类型字符串
            handler: 事件处理函数
        """
        self._emitter.once(event_type, handler)
        logger.debug(f"订阅一次性事件: {event_type}")
    
    def off(self, event_type: str, handler: Optional[Callable] = None) -> None:
        """取消订阅
        
        Args:
            event_type: 事件类型字符串
            handler: 要取消的处理函数（如为None则取消所有）
        """
        if handler is None:
            self._emitter.remove_all_listeners(event_type)
            logger.debug(f"取消事件所有订阅: {event_type}")
        else:
            self._emitter.remove_listener(event_type, handler)
            logger.debug(f"取消事件订阅: {event_type}")
    
    async def emit(self, event_type: str, data: Optional[Dict[str, Any]] = None) -> bool:
        """发布事件

        Args:
            event_type: 事件类型字符串
            data: 事件数据字典

        Returns:
            是否有处理器被调用

        Example:
            >>> await event_bus.emit("face_detected", {
            ...     "face_id": "user_001",
            ...     "confidence": 0.95
            ... })
        """
        event_record = {
            "type": event_type,
            "data": data or {},
            "timestamp": datetime.now().isoformat()
        }

        # 记录事件历史
        self._event_history.append(event_record)
        if len(self._event_history) > self._max_history:
            self._event_history = self._event_history[-self._max_history:]

        logger.info(f"发布事件: {event_type}")
        logger.debug(f"事件数据: {data}")

        # 发射事件
        try:
            # pyee 13.x emit 是同步的，但对于异步处理器需要特殊处理
            # 使用 emit 方法，pyee 会自动处理异步处理器
            self._emitter.emit(event_type, data)
            
            # 获取所有监听器并检查是否有异步的
            listeners = self._emitter.listeners(event_type)
            for listener in listeners:
                # 如果是异步函数，确保它被正确调度
                if asyncio.iscoroutinefunction(listener):
                    # 异步处理器已由 pyee 自动调度
                    pass
            
            return True
        except Exception as e:
            logger.error(f"事件处理失败: {event_type}, 错误: {e}")
            return False
    
    def get_history(self, event_type: Optional[str] = None, limit: int = 10) -> List[Dict[str, Any]]:
        """获取事件历史
        
        Args:
            event_type: 事件类型过滤（可选）
            limit: 返回数量限制，默认10
        
        Returns:
            事件历史记录列表
        """
        history = self._event_history
        
        if event_type:
            history = [e for e in history if e["type"] == event_type]
        
        return history[-limit:]
    
    def get_listener_count(self, event_type: str) -> int:
        """获取事件的订阅者数量
        
        Args:
            event_type: 事件类型字符串
        
        Returns:
            订阅者数量
        """
        return len(self._emitter.listeners(event_type))
    
    def clear_history(self) -> None:
        """清空事件历史"""
        self._event_history.clear()
        logger.debug("事件历史已清空")
    
    def get_stats(self) -> Dict[str, Any]:
        """获取事件总线统计信息
        
        Returns:
            统计信息字典
        """
        unique_events = set(e["type"] for e in self._event_history)
        return {
            "total_events": len(self._event_history),
            "unique_event_types": len(unique_events),
            "event_types": list(unique_events),
            "max_history": self._max_history
        }
