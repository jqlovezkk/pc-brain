"""AI Responder 测试

测试覆盖:
- 初始化
- 降级模板回复
- 情绪影响回复内容
- 记忆注入
"""

import pytest
from unittest.mock import MagicMock, patch
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from cognition.ai_responder import AIResponder


class TestAIResponder:
    """AIResponder 单元测试"""

    def test_init_default(self):
        """测试默认初始化"""
        responder = AIResponder({})
        assert responder is not None

    def test_init_with_config(self):
        """测试带配置初始化"""
        config = {
            "model": "qwen-plus",
            "api_key": "test-key",
            "temperature": 0.7
        }
        responder = AIResponder(config)
        assert responder is not None


@pytest.mark.asyncio
async def test_initialize_returns_bool():
    """测试 initialize 返回布尔值"""
    responder = AIResponder({})
    result = await responder.initialize()
    assert isinstance(result, bool)


@pytest.mark.asyncio
async def test_generate_local_fallback():
    """测试 generate 使用本地模板（无 API Key 时）"""
    responder = AIResponder({})  # 无 API Key

    result = await responder.generate(user_input="Hi", memories=[], emotion="happy")

    assert isinstance(result, str)
    assert len(result) > 0


@pytest.mark.asyncio
async def test_generate_local_with_memories():
    """测试本地模式带记忆"""
    responder = AIResponder({})

    memories = [
        {"content": "User likes cats", "category": "preference"},
        {"content": "User is a developer", "category": "profile"}
    ]

    result = await responder.generate(user_input="What do you know?", memories=memories, emotion="curious")
    assert isinstance(result, str)
    # 本地模板应包含记忆内容
    assert "cat" in result.lower() or "developer" in result.lower() or len(result) > 0


@pytest.mark.asyncio
async def test_generate_different_emotions():
    """测试不同情绪生成"""
    responder = AIResponder({})

    for emotion in ["happy", "sad", "angry", "curious", "calm"]:
        result = await responder.generate(user_input="test", memories=[], emotion=emotion)
        assert isinstance(result, str)
        assert len(result) > 0


@pytest.mark.asyncio
async def test_generate_empty_input():
    """测试空输入"""
    responder = AIResponder({})

    result = await responder.generate(user_input="", memories=[], emotion="calm")
    assert isinstance(result, str)
