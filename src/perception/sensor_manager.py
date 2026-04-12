"""传感器管理模块 - 统一管理所有外部传感器

支持传感器类型:
- 串口传感器 (Maixduino等开发板)
- GPIO传感器 (树莓派/香橙派)
- USB传感器 (摄像头、麦克风等)
- I2C传感器 (温湿度、超声波等)

使用示例:
    >>> sensor_mgr = SensorManager(config)
    >>> await sensor_mgr.initialize()
    >>> data = await sensor_mgr.read("serial_maixduino")
"""

from typing import Dict, Any, Optional, Callable, List
import logging
import asyncio
import os
import json
from datetime import datetime
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)


class BaseSensor(ABC):
    """传感器基类"""

    def __init__(self, sensor_id: str, sensor_type: str):
        self.sensor_id = sensor_id
        self.sensor_type = sensor_type
        self.is_connected = False
        self.last_reading = None
        self.last_update_time = None

    @abstractmethod
    async def initialize(self) -> bool:
        """初始化传感器"""
        pass

    @abstractmethod
    async def read(self) -> Optional[Dict[str, Any]]:
        """读取传感器数据"""
        pass

    @abstractmethod
    async def close(self) -> None:
        """关闭传感器"""
        pass

    def get_status(self) -> Dict[str, Any]:
        """获取传感器状态"""
        return {
            "sensor_id": self.sensor_id,
            "sensor_type": self.sensor_type,
            "is_connected": self.is_connected,
            "last_reading": self.last_reading,
            "last_update_time": self.last_update_time
        }


class SerialSensor(BaseSensor):
    """串口传感器 (Maixduino等)"""

    def __init__(self, sensor_id: str, config: Dict[str, Any]):
        super().__init__(sensor_id, "serial")
        self.port = config.get("port", "COM5")
        self.baudrate = config.get("baudrate", 115200)
        self.serial_conn = None
        self._buffer = ""
        self._callback = None

    async def initialize(self) -> bool:
        """初始化串口连接"""
        try:
            import serial
            import serial.tools.list_ports

            # 查找可用串口
            ports = serial.tools.list_ports.comports()
            available_ports = [p.device for p in ports]

            if self.port not in available_ports:
                logger.warning(f"串口 {self.port} 不存在，可用端口: {available_ports}")
                # 尝试自动选择
                for p in ports:
                    if 'ttyS' not in p.device and 'COM1' not in p.device:
                        self.port = p.device
                        break

            # 连接串口
            self.serial_conn = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                timeout=1
            )

            self.is_connected = True
            logger.info(f"串口传感器已连接: {self.port} @ {self.baudrate}")
            return True

        except ImportError:
            logger.error("pyserial未安装，请运行: pip install pyserial")
            return False
        except Exception as e:
            logger.error(f"串口初始化失败: {e}")
            return False

    async def read(self) -> Optional[Dict[str, Any]]:
        """读取串口数据"""
        if not self.serial_conn or not self.is_connected:
            return None

        try:
            if self.serial_conn.in_waiting > 0:
                data = self.serial_conn.read(self.serial_conn.in_waiting)
                self._buffer += data.decode('utf-8', errors='ignore')

                # 解析完整消息
                messages = []
                while '\n' in self._buffer:
                    line, self._buffer = self._buffer.split('\n', 1)
                    line = line.strip()
                    if line:
                        messages.append(self._parse_message(line))

                if messages:
                    self.last_reading = messages[-1]
                    self.last_update_time = datetime.now().isoformat()
                    return {"messages": messages}

            return None

        except Exception as e:
            logger.error(f"串口读取失败: {e}")
            return None

    async def write(self, data: str) -> bool:
        """写入串口数据"""
        if not self.serial_conn or not self.is_connected:
            return False

        try:
            self.serial_conn.write(f"{data}\n".encode('utf-8'))
            logger.debug(f"串口发送: {data}")
            return True
        except Exception as e:
            logger.error(f"串口写入失败: {e}")
            return False

    async def start_listening(self, callback: Callable) -> None:
        """开始监听串口数据

        Args:
            callback: 异步回调函数 async def callback(message: Dict)
        """
        self._callback = callback
        logger.info(f"开始监听串口: {self.port}")

        try:
            while self.is_connected:
                data = await self.read()
                if data and self._callback:
                    for msg in data.get("messages", []):
                        await self._callback(msg)
                await asyncio.sleep(0.01)
        except asyncio.CancelledError:
            logger.info("串口监听已停止")
        except Exception as e:
            logger.error(f"串口监听错误: {e}")

    def _parse_message(self, message: str) -> Dict[str, Any]:
        """解析串口消息"""
        try:
            # 尝试解析JSON
            return json.loads(message)
        except:
            # 普通文本消息
            return {
                "type": "text",
                "data": message,
                "timestamp": datetime.now().isoformat()
            }

    async def close(self) -> None:
        """关闭串口"""
        if self.serial_conn and self.serial_conn.is_open:
            self.serial_conn.close()
            self.is_connected = False
            logger.info("串口已关闭")


class GPIOSensor(BaseSensor):
    """GPIO传感器 (树莓派/香橙派)"""

    def __init__(self, sensor_id: str, config: Dict[str, Any]):
        super().__init__(sensor_id, "gpio")
        self.pin = config.get("pin", 0)
        self.mode = config.get("mode", "input")  # input/output
        self.pull_up_down = config.get("pull_up_down", "PUD_OFF")
        self._gpio_initialized = False

    async def initialize(self) -> bool:
        """初始化GPIO"""
        try:
            import RPi.GPIO as GPIO

            if not self._gpio_initialized:
                GPIO.setmode(GPIO.BCM)
                GPIO.setwarnings(False)
                self._gpio_initialized = True

            if self.mode == "input":
                pull_up_down = getattr(GPIO, self.pull_up_down)
                GPIO.setup(self.pin, GPIO.IN, pull_up_down=pull_up_down)
            else:
                GPIO.setup(self.pin, GPIO.OUT)

            self.is_connected = True
            logger.info(f"GPIO传感器已初始化: Pin {self.pin} ({self.mode})")
            return True

        except ImportError:
            logger.warning("RPi.GPIO不可用，跳过GPIO初始化")
            return False
        except Exception as e:
            logger.error(f"GPIO初始化失败: {e}")
            return False

    async def read(self) -> Optional[Dict[str, Any]]:
        """读取GPIO状态"""
        if not self.is_connected:
            return None

        try:
            import RPi.GPIO as GPIO
            value = GPIO.input(self.pin)
            self.last_reading = {"value": value}
            self.last_update_time = datetime.now().isoformat()
            return self.last_reading
        except Exception as e:
            logger.error(f"GPIO读取失败: {e}")
            return None

    async def write(self, value: int) -> bool:
        """写入GPIO状态"""
        if not self.is_connected or self.mode != "output":
            return False

        try:
            import RPi.GPIO as GPIO
            GPIO.output(self.pin, value)
            self.last_reading = {"value": value}
            self.last_update_time = datetime.now().isoformat()
            return True
        except Exception as e:
            logger.error(f"GPIO写入失败: {e}")
            return False

    async def close(self) -> None:
        """清理GPIO"""
        try:
            import RPi.GPIO as GPIO
            GPIO.cleanup(self.pin)
            self.is_connected = False
            logger.info(f"GPIO {self.pin} 已清理")
        except:
            pass


class USBSensor(BaseSensor):
    """USB传感器 (USB麦克风、摄像头等)"""

    def __init__(self, sensor_id: str, config: Dict[str, Any]):
        super().__init__(sensor_id, "usb")
        self.device_index = config.get("device_index", 0)
        self.device_type = config.get("device_type", "audio")  # audio/video

    async def initialize(self) -> bool:
        """初始化USB设备"""
        try:
            if self.device_type == "audio":
                import pyaudio
                self.audio = pyaudio.PyAudio()
                self.is_connected = True
                logger.info(f"USB音频设备已初始化: 设备 {self.device_index}")
                return True
            elif self.device_type == "video":
                import cv2
                self.camera = cv2.VideoCapture(self.device_index)
                self.is_connected = self.camera.isOpened()
                logger.info(f"USB视频设备已初始化: 设备 {self.device_index}")
                return self.is_connected
            else:
                logger.error(f"未知的USB设备类型: {self.device_type}")
                return False
        except Exception as e:
            logger.error(f"USB设备初始化失败: {e}")
            return False

    async def read(self) -> Optional[Dict[str, Any]]:
        """读取USB设备数据"""
        if not self.is_connected:
            return None

        try:
            if self.device_type == "video" and hasattr(self, 'camera'):
                ret, frame = self.camera.read()
                if ret:
                    self.last_reading = {
                        "frame_shape": frame.shape,
                        "timestamp": datetime.now().isoformat()
                    }
                    return self.last_reading
            return None
        except Exception as e:
            logger.error(f"USB设备读取失败: {e}")
            return None

    async def close(self) -> None:
        """关闭USB设备"""
        try:
            if self.device_type == "audio" and hasattr(self, 'audio'):
                self.audio.terminate()
            elif self.device_type == "video" and hasattr(self, 'camera'):
                self.camera.release()
            self.is_connected = False
            logger.info("USB设备已关闭")
        except Exception as e:
            logger.error(f"USB设备关闭失败: {e}")


class SensorManager:
    """传感器管理器 - 统一管理所有传感器

    特性:
    - 多类型传感器支持
    - 热插拔检测
    - 自动重连
    - 事件驱动

    Attributes:
        _config: 传感器配置
        _sensors: 传感器字典
        _event_callback: 事件回调函数
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """初始化传感器管理器

        Args:
            config: 传感器配置
        """
        self._config = config or {}
        self._sensors: Dict[str, BaseSensor] = {}
        self._event_callback: Optional[Callable] = None
        self._running = False

        logger.info("SensorManager初始化完成")

    async def initialize(self) -> bool:
        """初始化所有配置的传感器

        Returns:
            是否初始化成功
        """
        logger.info("开始初始化传感器...")

        sensors_config = self._config.get("sensors", [])

        if not sensors_config:
            logger.warning("没有配置的传感器")
            return False

        success_count = 0

        for sensor_cfg in sensors_config:
            sensor_id = sensor_cfg.get("id")
            sensor_type = sensor_cfg.get("type")

            if not sensor_id or not sensor_type:
                continue

            sensor = self._create_sensor(sensor_id, sensor_type, sensor_cfg)

            if sensor:
                success = await sensor.initialize()
                if success:
                    self._sensors[sensor_id] = sensor
                    success_count += 1
                    logger.info(f"✅ 传感器 {sensor_id} 初始化成功")
                else:
                    logger.warning(f"❌ 传感器 {sensor_id} 初始化失败")

        logger.info(f"传感器初始化完成: {success_count}/{len(sensors_config)} 成功")
        return success_count > 0

    def _create_sensor(self, sensor_id: str, sensor_type: str, config: Dict[str, Any]) -> Optional[BaseSensor]:
        """创建传感器实例

        Args:
            sensor_id: 传感器ID
            sensor_type: 传感器类型
            config: 传感器配置

        Returns:
            传感器实例
        """
        if sensor_type == "serial":
            return SerialSensor(sensor_id, config.get("serial", {}))
        elif sensor_type == "gpio":
            return GPIOSensor(sensor_id, config.get("gpio", {}))
        elif sensor_type == "usb":
            return USBSensor(sensor_id, config.get("usb", {}))
        else:
            logger.error(f"未知的传感器类型: {sensor_type}")
            return None

    async def read(self, sensor_id: str) -> Optional[Dict[str, Any]]:
        """读取指定传感器数据

        Args:
            sensor_id: 传感器ID

        Returns:
            传感器数据
        """
        sensor = self._sensors.get(sensor_id)
        if not sensor:
            logger.error(f"传感器不存在: {sensor_id}")
            return None

        return await sensor.read()

    async def read_all(self) -> Dict[str, Dict[str, Any]]:
        """读取所有传感器数据

        Returns:
            所有传感器的数据
        """
        results = {}

        for sensor_id, sensor in self._sensors.items():
            data = await sensor.read()
            if data:
                results[sensor_id] = data

        return results

    async def write_to_sensor(self, sensor_id: str, data: Any) -> bool:
        """写入传感器数据 (适用于可写传感器)

        Args:
            sensor_id: 传感器ID
            data: 要写入的数据

        Returns:
            是否写入成功
        """
        sensor = self._sensors.get(sensor_id)
        if not sensor:
            logger.error(f"传感器不存在: {sensor_id}")
            return False

        if hasattr(sensor, 'write'):
            return await sensor.write(data)
        else:
            logger.warning(f"传感器 {sensor_id} 不支持写入")
            return False

    async def start_listening(self, sensor_id: str, callback: Callable) -> None:
        """开始监听传感器数据

        Args:
            sensor_id: 传感器ID
            callback: 异步回调函数
        """
        sensor = self._sensors.get(sensor_id)
        if not sensor:
            logger.error(f"传感器不存在: {sensor_id}")
            return

        if hasattr(sensor, 'start_listening'):
            await sensor.start_listening(callback)
        else:
            logger.warning(f"传感器 {sensor_id} 不支持监听")

    def get_sensor_status(self, sensor_id: str) -> Optional[Dict[str, Any]]:
        """获取传感器状态

        Args:
            sensor_id: 传感器ID

        Returns:
            传感器状态信息
        """
        sensor = self._sensors.get(sensor_id)
        if not sensor:
            return None

        return sensor.get_status()

    def get_all_status(self) -> Dict[str, Dict[str, Any]]:
        """获取所有传感器状态

        Returns:
            所有传感器的状态
        """
        return {
            sensor_id: sensor.get_status()
            for sensor_id, sensor in self._sensors.items()
        }

    async def close_sensor(self, sensor_id: str) -> bool:
        """关闭指定传感器

        Args:
            sensor_id: 传感器ID

        Returns:
            是否关闭成功
        """
        sensor = self._sensors.get(sensor_id)
        if not sensor:
            return False

        await sensor.close()
        del self._sensors[sensor_id]
        logger.info(f"传感器 {sensor_id} 已关闭")
        return True

    async def close_all(self) -> None:
        """关闭所有传感器"""
        logger.info("关闭所有传感器...")

        for sensor_id, sensor in self._sensors.items():
            try:
                await sensor.close()
            except Exception as e:
                logger.error(f"关闭传感器 {sensor_id} 失败: {e}")

        self._sensors.clear()
        self._running = False
        logger.info("所有传感器已关闭")

    def add_sensor(self, sensor_id: str, sensor: BaseSensor) -> None:
        """动态添加传感器

        Args:
            sensor_id: 传感器ID
            sensor: 传感器实例
        """
        self._sensors[sensor_id] = sensor
        logger.info(f"动态添加传感器: {sensor_id}")

    def remove_sensor(self, sensor_id: str) -> bool:
        """移除传感器

        Args:
            sensor_id: 传感器ID

        Returns:
            是否移除成功
        """
        if sensor_id in self._sensors:
            del self._sensors[sensor_id]
            logger.info(f"移除传感器: {sensor_id}")
            return True
        return False

    def get_stats(self) -> Dict[str, Any]:
        """获取传感器管理器统计信息

        Returns:
            统计信息字典
        """
        return {
            "total_sensors": len(self._sensors),
            "connected_sensors": sum(1 for s in self._sensors.values() if s.is_connected),
            "sensor_types": list(set(s.sensor_type for s in self._sensors.values())),
            "sensors": {
                sensor_id: sensor.get_status()
                for sensor_id, sensor in self._sensors.items()
            }
        }
