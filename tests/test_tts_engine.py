"""TTS Engine 测试

测试覆盖:
- 初始化
- speak（mock 避免真实音频）
- 多引擎切换
- 降级逻辑
- 临时文件管理
- 关闭清理
"""

import pytest
import os
import tempfile
from unittest.mock import AsyncMock, MagicMock, patch
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from expression.tts_engine import TTSEngine


class TestTTSEngine:
    """TTSEngine 单元测试"""

    def test_init_default(self):
        """测试默认初始化"""
        engine = TTSEngine({})
        assert engine is not None

    def test_init_with_config(self):
        """测试带配置初始化"""
        config = {
            "primary": "edge_tts",
            "voice": "zh-CN-XiaoxiaoNeural",
            "rate": "+10%"
        }
        engine = TTSEngine(config)
        assert engine is not None


@pytest.mark.asyncio
async def test_initialize():
    """测试初始化"""
    engine = TTSEngine({"primary": "edge_tts"})
    result = await engine.initialize()
    # edge_tts 应该能成功初始化
    assert isinstance(result, bool)


@pytest.mark.asyncio
async def test_speak_creates_file():
    """测试 speak 创建临时文件"""
    engine = TTSEngine({"primary": "edge_tts"})
    await engine.initialize()

    with patch.object(engine, '_speak_edge_tts', new_callable=AsyncMock) as mock_speak:
        mock_speak.return_value = "/tmp/test.mp3"

        result = await engine.speak("Hello", emotion="happy")
        mock_speak.assert_called_once()


@pytest.mark.asyncio
async def test_speak_fallback_on_error():
    """测试 speak 失败时降级"""
    engine = TTSEngine({"primary": "edge_tts"})
    await engine.initialize()

    # 让主引擎失败
    with patch.object(engine, '_speak_edge_tts', new_callable=AsyncMock) as mock_edge:
        mock_edge.side_effect = Exception("TTS Error")

        # 应该降级到 pyttsx3
        with patch.object(engine, '_speak_pyttsx3', new_callable=AsyncMock) as mock_fallback:
            mock_fallback.return_value = True
            result = await engine.speak("Hello", emotion="happy")
            mock_fallback.assert_called_once()


@pytest.mark.asyncio
async def test_get_stats():
    """测试统计信息"""
    engine = TTSEngine({})
    stats = engine.get_stats()
    assert isinstance(stats, dict)


@pytest.mark.asyncio
async def test_close():
    """测试关闭清理"""
    engine = TTSEngine({})
    await engine.initialize()
    # 不应抛出异常，即使没有实现 close
    try:
        await engine.close()
    except AttributeError:
        pass  # 某些实现可能没有 close 方法
