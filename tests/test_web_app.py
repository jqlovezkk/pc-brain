"""Web App 测试

测试覆盖:
- REST API 端点
- 状态查询
- 记忆操作
- 配置管理
- 日志查看
- 聊天接口（mock）
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))


@pytest.fixture
def mock_brain():
    """Mock PCBrain 实例"""
    mock = MagicMock()
    mock.get_status.return_value = {
        "state": {"status": "running"},
        "emotion": {"emotion": "happy", "valence": 0.5},
        "memory": {"total_memories": 10, "short_term": 5, "mid_term": 3, "long_term": 2},
        "perception": {"stt": {}, "vision": {}, "sensors": {}},
        "expression": {"tts": {}}
    }
    mock.memory._short_term = [{"id": "1", "content": "test memory"}]
    mock.memory._mid_term = []
    mock.memory._long_term = {}
    mock.memory.get_stats.return_value = {"total_memories": 1}
    mock.memory.recall.return_value = []
    mock.memory.store.return_value = None
    mock.memory._save_to_disk.return_value = None
    mock.emotion.get_state.return_value = {"emotion": "happy"}
    mock.emotion.update = AsyncMock()
    mock.ai.generate = AsyncMock(return_value="AI response")
    mock.event_bus.emit = AsyncMock()
    return mock


@pytest.fixture
def app(mock_brain):
    """创建测试应用"""
    from fastapi.testclient import TestClient
    from src.ui.web_app import app, brain_instance

    # 注入 mock brain
    import src.ui.web_app as web_app_module
    web_app_module.brain_instance = mock_brain

    return TestClient(app)


def test_index_page(app):
    """测试首页返回 HTML"""
    response = app.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers.get("content-type", "")


def test_get_status(app):
    """测试状态查询"""
    response = app.get("/api/status")
    assert response.status_code == 200
    data = response.json()
    assert "state" in data
    assert "emotion" in data
    assert "memory" in data


def test_get_memory(app):
    """测试记忆查询"""
    response = app.get("/api/memory")
    assert response.status_code == 200
    data = response.json()
    assert "short_term" in data
    assert "mid_term" in data
    assert "long_term" in data
    assert "stats" in data


def test_memory_clear(app, mock_brain):
    """测试清空记忆"""
    mock_brain.memory.clear = MagicMock()

    response = app.post("/api/memory/action", json={"action": "clear"})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"


def test_memory_delete_not_found(app):
    """测试删除不存在的记忆"""
    response = app.post("/api/memory/action", json={"action": "delete", "memory_id": "nonexistent"})
    assert response.status_code == 404


def test_memory_invalid_action(app):
    """测试无效记忆操作"""
    response = app.post("/api/memory/action", json={"action": "invalid"})
    assert response.status_code == 400


def test_get_config(app):
    """测试配置查询"""
    # Mock brain.config 为可序列化字典
    app.application_context = MagicMock()
    import src.ui.web_app as web_app_module
    original_config = web_app_module.brain_instance.config
    web_app_module.brain_instance.config = {"tts": {"voice": "test"}, "ai": {"api_key": "secret"}}

    response = app.get("/api/config")
    assert response.status_code == 200

    # 恢复
    web_app_module.brain_instance.config = original_config


def test_get_logs(app):
    """测试日志查询"""
    response = app.get("/api/logs?lines=10")
    assert response.status_code == 200
    data = response.json()
    assert "logs" in data
    assert "total_lines" in data


def test_chat_post(app, mock_brain):
    """测试 POST 聊天接口"""
    response = app.post("/api/chat", json={"role": "user", "content": "Hello"})
    assert response.status_code == 200
    data = response.json()
    assert "role" in data
    assert "content" in data
    assert data["role"] == "assistant"


def test_status_uninitialized():
    """测试未初始化时访问 API"""
    import src.ui.web_app as web_app_module
    original = web_app_module.brain_instance
    web_app_module.brain_instance = None

    from fastapi.testclient import TestClient
    from src.ui.web_app import app

    client = TestClient(app, raise_server_exceptions=False)
    response = client.get("/api/status")
    assert response.status_code == 503

    # 恢复
    web_app_module.brain_instance = original
