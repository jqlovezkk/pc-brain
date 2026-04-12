"""事件总线测试"""
import pytest
import asyncio
from core.event_bus import EventBus


class TestEventBus:
    """事件总线测试类"""
    
    def test_initialization(self, event_bus):
        """测试初始化"""
        assert event_bus is not None
        assert event_bus._max_history == 50
        assert len(event_bus._event_history) == 0
    
    def test_subscribe_and_emit(self, event_bus):
        """测试订阅和发布事件"""
        received_data = []
        
        @event_bus.on("test_event")
        async def on_test(data):
            received_data.append(data)
        
        # 同步运行异步事件
        asyncio.get_event_loop().run_until_complete(
            event_bus.emit("test_event", {"key": "value"})
        )
        
        assert len(received_data) == 1
        assert received_data[0]["key"] == "value"
    
    def test_multiple_subscribers(self, event_bus):
        """测试多订阅者"""
        counter = {"count": 0}
        
        @event_bus.on("increment")
        async def handler1(data):
            counter["count"] += 1
        
        @event_bus.on("increment")
        async def handler2(data):
            counter["count"] += 2
        
        asyncio.get_event_loop().run_until_complete(
            event_bus.emit("increment", {})
        )
        
        assert counter["count"] == 3
    
    def test_event_history(self, event_bus):
        """测试事件历史"""
        asyncio.get_event_loop().run_until_complete(
            event_bus.emit("event1", {"data": 1})
        )
        asyncio.get_event_loop().run_until_complete(
            event_bus.emit("event2", {"data": 2})
        )
        
        history = event_bus.get_history()
        assert len(history) == 2
        
        # 测试过滤
        history = event_bus.get_history(event_type="event1")
        assert len(history) == 1
    
    def test_event_history_limit(self, event_bus):
        """测试历史记录限制"""
        for i in range(60):  # 超过max_history=50
            asyncio.get_event_loop().run_until_complete(
                event_bus.emit("test", {"i": i})
            )
        
        history = event_bus.get_history()
        assert len(history) <= 50
    
    def test_get_listener_count(self, event_bus):
        """测试监听器计数"""
        @event_bus.on("test")
        async def handler1(data):
            pass
        
        @event_bus.on("test")
        async def handler2(data):
            pass
        
        count = event_bus.get_listener_count("test")
        assert count == 2
    
    def test_get_stats(self, event_bus):
        """测试统计信息"""
        asyncio.get_event_loop().run_until_complete(
            event_bus.emit("event1", {})
        )
        asyncio.get_event_loop().run_until_complete(
            event_bus.emit("event2", {})
        )
        
        stats = event_bus.get_stats()
        assert stats["total_events"] == 2
        assert stats["unique_event_types"] == 2
    
    def test_clear_history(self, event_bus):
        """测试清空历史"""
        asyncio.get_event_loop().run_until_complete(
            event_bus.emit("test", {})
        )
        
        event_bus.clear_history()
        assert len(event_bus._event_history) == 0
