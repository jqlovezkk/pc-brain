"""记忆系统测试"""
import pytest
import os
import shutil
from cognition.memory_system import MemorySystem


class TestMemorySystem:
    """记忆系统测试类"""
    
    def test_initialization(self, memory_system):
        """测试初始化"""
        assert memory_system is not None
        assert memory_system.size() >= 0
    
    def test_store_memory(self, memory_system):
        """测试存储记忆"""
        result = memory_system.store("用户喜欢红色", {"category": "preference"})
        assert result is True
        assert memory_system.size() == 1
    
    def test_store_empty_content(self, memory_system):
        """测试存储空内容"""
        result = memory_system.store("")
        assert result is False
        
        result = memory_system.store("   ")
        assert result is False
    
    def test_recall_memory(self, memory_system):
        """测试检索记忆"""
        memory_system.store("用户喜欢红色物体", {"category": "preference"})
        memory_system.store("今天天气很好", {"category": "event"})
        
        results = memory_system.recall("红色")
        assert len(results) >= 1
        assert any("红色" in r["content"] for r in results)
    
    def test_recall_with_categories(self, memory_system):
        """测试按类别检索"""
        memory_system.store("用户喜欢红色", {"category": "preference"})
        memory_system.store("检测到人脸", {"category": "event"})
        
        results = memory_system.recall("用户", categories=["preference"])
        assert len(results) >= 1
        
        results = memory_system.recall("用户", categories=["event"])
        assert len(results) == 0
    
    def test_recall_limit(self, memory_system):
        """测试检索数量限制"""
        for i in range(10):
            memory_system.store(f"记忆{i}", {"category": "event"})
        
        results = memory_system.recall("记忆", k=3)
        assert len(results) <= 3
    
    def test_short_term_overflow(self, memory_system):
        """测试短期记忆溢出"""
        # 存储超过max_short_term(5)的记忆
        for i in range(8):
            memory_system.store(f"记忆{i}", {"category": "event"})
        
        assert len(memory_system._short_term) <= 5
        # 部分记忆应该溢出到中期
        assert len(memory_system._mid_term) > 0
    
    def test_get_stats(self, memory_system):
        """测试统计信息"""
        memory_system.store("记忆1", {"category": "preference"})
        memory_system.store("记忆2", {"category": "event"})
        
        stats = memory_system.get_stats()
        assert "short_term_count" in stats
        assert "mid_term_count" in stats
        assert "total_memories" in stats
        assert stats["total_memories"] == 2
    
    def test_clear_memory(self, memory_system):
        """测试清空记忆"""
        memory_system.store("记忆1")
        memory_system.store("记忆2")
        
        memory_system.clear()
        assert memory_system.size() == 0
    
    def test_persistence(self, memory_system):
        """测试持久化"""
        test_dir = memory_system._data_dir
        
        memory_system.store("持久化测试", {"category": "test"})
        
        # 创建新实例并加载
        new_memory = MemorySystem({
            "max_short_term": 5,
            "data_dir": test_dir
        })
        
        # 验证数据已加载
        assert new_memory.size() >= 1
        
        # 清理测试数据
        if os.path.exists(test_dir):
            shutil.rmtree(test_dir)
