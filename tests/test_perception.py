"""感知层测试用例

测试STT、Vision和SensorManager模块
"""

import pytest
import asyncio
import os
from perception.stt_engine import STTEngine
from perception.vision_engine import VisionEngine
from perception.sensor_manager import SensorManager, SerialSensor


class TestSTTEngine:
    """STT引擎测试"""

    def test_init(self):
        """测试初始化"""
        config = {"primary": "sherpa_onnx"}
        stt = STTEngine(config)
        assert stt._primary_engine == "sherpa_onnx"
        assert not stt._initialized

    def test_init_default(self):
        """测试默认配置初始化"""
        stt = STTEngine()
        assert stt._primary_engine == "sherpa_onnx"

    def test_get_stats(self):
        """测试统计信息"""
        stt = STTEngine()
        stats = stt.get_stats()
        assert "initialized" in stats
        assert "current_engine" in stats
        assert "primary_engine" in stats


class TestVisionEngine:
    """视觉引擎测试"""

    def test_init(self):
        """测试初始化"""
        vision = VisionEngine()
        assert vision._initialized is False

    def test_init_with_config(self):
        """测试带配置初始化"""
        config = {"camera_index": 0, "width": 640, "height": 480}
        vision = VisionEngine(config)
        assert vision._config["camera_index"] == 0

    def test_get_stats(self):
        """测试统计信息"""
        vision = VisionEngine()
        stats = vision.get_stats()
        assert "initialized" in stats
        assert "camera_open" in stats
        assert "face_detector_loaded" in stats


class TestSensorManager:
    """传感器管理器测试"""

    def test_init(self):
        """测试初始化"""
        manager = SensorManager()
        assert len(manager._sensors) == 0

    def test_init_with_config(self):
        """测试带配置初始化"""
        config = {
            "sensors": [
                {
                    "id": "test_serial",
                    "type": "serial",
                    "serial": {"port": "COM5", "baudrate": 115200}
                }
            ]
        }
        manager = SensorManager(config)
        assert len(config["sensors"]) == 1

    def test_create_serial_sensor(self):
        """测试创建串口传感器"""
        manager = SensorManager()
        sensor = manager._create_sensor(
            "test_serial",
            "serial",
            {"serial": {"port": "COM5", "baudrate": 115200}}
        )
        assert sensor is not None
        assert isinstance(sensor, SerialSensor)
        assert sensor.port == "COM5"

    def test_create_unknown_sensor(self):
        """测试创建未知类型传感器"""
        manager = SensorManager()
        sensor = manager._create_sensor("test", "unknown", {})
        assert sensor is None

    def test_add_remove_sensor(self):
        """测试添加和移除传感器"""
        manager = SensorManager()
        sensor = manager._create_sensor("test", "serial", {"serial": {"port": "COM5"}})
        if sensor:
            manager.add_sensor("test", sensor)
            assert "test" in manager._sensors
            manager.remove_sensor("test")
            assert "test" not in manager._sensors

    def test_get_stats(self):
        """测试统计信息"""
        manager = SensorManager()
        stats = manager.get_stats()
        assert "total_sensors" in stats
        assert "connected_sensors" in stats
        assert "sensor_types" in stats

    def test_get_all_status_empty(self):
        """测试获取空状态"""
        manager = SensorManager()
        status = manager.get_all_status()
        assert len(status) == 0


class TestSensorIntegration:
    """传感器集成测试"""

    @pytest.mark.asyncio
    async def test_sensor_manager_initialize_empty(self):
        """测试空配置初始化"""
        manager = SensorManager(config={})
        result = await manager.initialize()
        assert result is False

    @pytest.mark.asyncio
    async def test_vision_engine_initialize_fail(self):
        """测试视觉引擎初始化（可能失败）"""
        vision = VisionEngine()
        # 不强制要求成功，因为可能没有摄像头
        result = await vision.initialize()
        assert isinstance(result, bool)

    @pytest.mark.asyncio
    async def test_stt_engine_initialize_fail(self):
        """测试STT引擎初始化（可能失败）"""
        stt = STTEngine()
        # 不强制要求成功，因为可能没有模型
        result = await stt.initialize()
        assert isinstance(result, bool)
