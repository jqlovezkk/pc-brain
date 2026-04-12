"""测试配置文件"""
import sys
import os

# 添加src目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import pytest


@pytest.fixture
def event_bus():
    """创建事件总线实例"""
    from core.event_bus import EventBus
    return EventBus(max_history=50)


@pytest.fixture
def state_manager():
    """创建状态管理器实例"""
    from core.state_manager import StateManager
    return StateManager()


@pytest.fixture
def memory_system():
    """创建记忆系统实例"""
    from cognition.memory_system import MemorySystem
    import shutil
    
    test_dir = os.path.join(os.path.dirname(__file__), '..', 'test_data')
    
    # 清理测试目录确保 isolation
    if os.path.exists(test_dir):
        shutil.rmtree(test_dir)
    os.makedirs(test_dir, exist_ok=True)
    
    config = {
        "max_short_term": 5,
        "max_mid_term": 20,
        "data_dir": test_dir
    }
    return MemorySystem(config)


@pytest.fixture
def emotion_engine():
    """创建情绪引擎实例"""
    from cognition.emotion_engine import EmotionEngine
    config = {"decay_rate": 0.01}
    return EmotionEngine(config)
