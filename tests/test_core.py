"""核心模块测试 - StateManager + Brain 协调流程

测试覆盖:
- StateManager: 状态更新/查询/持久化/错误记录/生命周期
- Brain: 初始化/启动/关闭/状态查询（mock 依赖）
"""

import pytest
import json
import os
import tempfile
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import sys
from pathlib import Path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from core.state_manager import StateManager


# ============ StateManager 测试 ============

class TestStateManager:
    """StateManager 单元测试"""

    def setup_method(self):
        """每个测试前创建新实例"""
        self.state_mgr = StateManager({})

    def test_init_default_state(self):
        """测试初始化状态"""
        state = self.state_mgr.get_state()
        assert state["status"] == "initializing"
        assert state["error_count"] == 0
        assert state["modules"] == {}
        assert "started_at" in state

    def test_update_state(self):
        """测试状态更新"""
        self.state_mgr.update_state("status", "running")
        assert self.state_mgr.get_state("status") == "running"
        assert "last_activity" in self.state_mgr.get_state()

    def test_update_state_records_history(self):
        """测试状态变更会记录历史"""
        initial_len = len(self.state_mgr._history)
        self.state_mgr.update_state("status", "running")
        assert len(self.state_mgr._history) == initial_len + 1
        record = self.state_mgr._history[-1]
        assert record["key"] == "status"
        assert record["old_value"] == "initializing"
        assert record["new_value"] == "running"

    def test_get_state_returns_copy(self):
        """测试 get_state 返回副本"""
        state1 = self.state_mgr.get_state()
        state1["status"] = "modified"
        assert self.state_mgr.get_state("status") != "modified"

    def test_get_state_by_key(self):
        """测试按 key 获取状态"""
        assert self.state_mgr.get_state("status") == "initializing"
        assert self.state_mgr.get_state("nonexistent") is None

    def test_update_module_status(self):
        """测试模块状态更新"""
        self.state_mgr.update_module_status("stt", "ready")
        assert self.state_mgr.is_module_ready("stt")
        # 不存在的模块返回 False
        assert not self.state_mgr.is_module_ready("unknown_module")

    def test_is_module_ready(self):
        """测试模块就绪检查"""
        assert not self.state_mgr.is_module_ready("unknown")
        self.state_mgr.update_module_status("vision", "ready")
        assert self.state_mgr.is_module_ready("vision")
        self.state_mgr.update_module_status("vision", "error")
        assert not self.state_mgr.is_module_ready("vision")

    def test_record_error(self):
        """测试错误记录"""
        initial_count = self.state_mgr.get_state("error_count")
        self.state_mgr.record_error("stt", "Connection failed")
        assert self.state_mgr.get_state("error_count") == initial_count + 1
        errors = self.state_mgr.get_state("errors")
        assert len(errors) == 1
        assert errors[0]["module"] == "stt"
        assert "Connection failed" in errors[0]["error"]

    def test_record_multiple_errors(self):
        """测试多条错误记录"""
        self.state_mgr.record_error("stt", "Error 1")
        self.state_mgr.record_error("vision", "Error 2")
        assert self.state_mgr.get_state("error_count") == 2
        assert len(self.state_mgr.get_state("errors")) == 2

    def test_save_and_load_state(self):
        """测试状态持久化和加载"""
        self.state_mgr.update_state("status", "running")
        self.state_mgr.update_module_status("stt", "ready")

        with tempfile.NamedTemporaryFile(suffix='.json', delete=False) as f:
            filepath = f.name

        try:
            # 保存
            assert self.state_mgr.save_state(filepath) is True
            assert os.path.exists(filepath)

            # 加载到新实例
            new_mgr = StateManager({})
            assert new_mgr.load_state(filepath) is True
            assert new_mgr.get_state("status") == "running"
            assert new_mgr.is_module_ready("stt")
        finally:
            os.unlink(filepath)

    def test_save_state_to_nonexistent_dir(self):
        """测试保存到不存在的目录"""
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = os.path.join(tmpdir, "subdir", "state.json")
            assert self.state_mgr.save_state(filepath) is True
            assert os.path.exists(filepath)

    def test_load_state_from_nonexistent_file(self):
        """测试从不存在的文件加载"""
        assert self.state_mgr.load_state("/nonexistent/path/state.json") is False

    def test_reset(self):
        """测试重置"""
        self.state_mgr.update_state("status", "running")
        self.state_mgr.update_module_status("stt", "ready")
        self.state_mgr.record_error("test", "err")

        self.state_mgr.reset()

        state = self.state_mgr.get_state()
        assert state["status"] == "initializing"
        assert state["error_count"] == 0
        assert state["modules"] == {}
        assert len(self.state_mgr._history) == 0

    def test_get_uptime(self):
        """测试运行时间计算"""
        uptime = self.state_mgr.get_uptime()
        assert isinstance(uptime, float)
        assert uptime >= 0

    def test_get_stats(self):
        """测试统计信息"""
        self.state_mgr.update_module_status("stt", "ready")
        self.state_mgr.update_module_status("vision", "ready")
        self.state_mgr.update_module_status("tts", "error")

        stats = self.state_mgr.get_stats()
        assert stats["status"] == "initializing"
        assert stats["module_count"] == 3
        assert stats["ready_modules"] == 2
        assert stats["error_count"] == 0
        assert stats["uptime_seconds"] >= 0

    def test_state_history_limit(self):
        """测试历史记录上限"""
        for i in range(150):
            self.state_mgr.update_state("counter", i)

        assert len(self.state_mgr._history) <= 100


# ============ Brain 协调流程测试（Mock 依赖） ============

@pytest.fixture
def mock_modules():
    """Mock 所有 brain 依赖的模块"""
    with patch("core.brain.EventBus") as mock_bus, \
         patch("core.brain.StateManager") as mock_state, \
         patch("core.brain.MemorySystem") as mock_mem, \
         patch("core.brain.EmotionEngine") as mock_emo, \
         patch("core.brain.AIResponder") as mock_ai, \
         patch("core.brain.STTEngine") as mock_stt, \
         patch("core.brain.VisionEngine") as mock_vision, \
         patch("core.brain.SensorManager") as mock_sensors, \
         patch("expression.tts_engine.TTSEngine") as mock_tts:

        # 配置 mock 返回值
        mock_bus.return_value = MagicMock()
        mock_state.return_value = MagicMock()
        mock_state.return_value.get_state.return_value = "ready"
        mock_mem.return_value = MagicMock()
        mock_emo.return_value = MagicMock()
        mock_emo.return_value.get_state.return_value = {"emotion": "happy"}
        mock_ai.return_value = MagicMock()
        mock_ai.return_value.initialize = AsyncMock(return_value=True)
        mock_ai.return_value.generate = AsyncMock(return_value="Hello!")
        mock_stt.return_value = MagicMock()
        mock_stt.return_value.initialize = AsyncMock(return_value=False)
        mock_stt.return_value.get_stats.return_value = {}
        mock_vision.return_value = MagicMock()
        mock_vision.return_value.initialize = AsyncMock(return_value=True)
        mock_vision.return_value.get_stats.return_value = {}
        mock_vision.return_value.release = AsyncMock()
        mock_sensors.return_value = MagicMock()
        mock_sensors.return_value.initialize = AsyncMock(return_value=True)
        mock_sensors.return_value.get_stats.return_value = {}
        mock_sensors.return_value.close_all = AsyncMock()
        mock_tts.return_value = MagicMock()
        mock_tts.return_value.initialize = AsyncMock(return_value=True)
        mock_tts.return_value.get_stats.return_value = {}
        mock_tts.return_value.close = AsyncMock()

        yield {
            "bus": mock_bus,
            "state": mock_state,
            "memory": mock_mem,
            "emotion": mock_emo,
            "ai": mock_ai,
            "stt": mock_stt,
            "vision": mock_vision,
            "sensors": mock_sensors,
            "tts": mock_tts,
        }


@pytest.mark.asyncio
async def test_brain_initialization(mock_modules):
    """测试 Brain 初始化"""
    from core.brain import PCBrain

    brain = PCBrain({})
    result = await brain.initialize()

    assert result is True
    assert brain.event_bus is not None
    assert brain.memory is not None
    assert brain.emotion is not None
    assert brain.ai is not None


@pytest.mark.asyncio
async def test_brain_shutdown(mock_modules):
    """测试 Brain 关闭"""
    from core.brain import PCBrain

    brain = PCBrain({})
    await brain.initialize()
    await brain.shutdown()

    # 验证所有模块被正确关闭
    mock_modules["stt"].return_value.close.assert_called_once()
    mock_modules["tts"].return_value.close.assert_called_once()


@pytest.mark.asyncio
async def test_brain_get_status(mock_modules):
    """测试 Brain 状态查询"""
    from core.brain import PCBrain

    brain = PCBrain({})
    await brain.initialize()

    status = brain.get_status()
    assert "state" in status
    assert "emotion" in status
    assert "memory" in status
    assert "perception" in status
    assert "expression" in status
