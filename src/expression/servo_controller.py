"""舵机控制模块 - 精确运动控制

支持功能:
- 单舵机角度控制
- 多舵机协同运动
- 平滑插值动画
- 位置限制保护

使用示例:
    >>> servo = ServoController(pin=18)
    >>> await servo.move_to(90)
"""

from typing import Dict, Any, Optional, List
import logging
import asyncio
import time

logger = logging.getLogger(__name__)


class ServoController:
    """舵机控制器 - 精确运动控制
    
    特性:
    - PWM控制
    - 平滑插值
    - 安全限制
    - 多舵机协同
    
    Attributes:
        _pin: GPIO引脚号
        _servo: GPIO PWM实例
        _current_angle: 当前角度
        _min_angle: 最小角度限制
        _max_angle: 最大角度限制
    """
    
    def __init__(self, pin: int, config: Optional[Dict[str, Any]] = None) -> None:
        """初始化舵机控制器
        
        Args:
            pin: GPIO引脚号
            config: 配置字典
        """
        self._pin = pin
        self._config = config or {}
        self._servo = None
        self._current_angle = self._config.get("init_angle", 90)
        self._min_angle = self._config.get("min_angle", 0)
        self._max_angle = self._config.get("max_angle", 180)
        self._frequency = 50  # PWM频率50Hz
        self._initialized = False
        
        logger.info(f"ServoController初始化完成 (Pin: {pin})")
    
    async def initialize(self) -> bool:
        """初始化舵机
        
        Returns:
            是否初始化成功
        """
        try:
            import RPi.GPIO as GPIO
            
            # 设置GPIO模式
            GPIO.setmode(GPIO.BCM)
            GPIO.setup(self._pin, GPIO.OUT)
            
            # 创建PWM实例
            self._servo = GPIO.PWM(self._pin, self._frequency)
            self._servo.start(0)
            
            # 移动到初始位置
            await self._move_to_raw(self._current_angle)
            
            self._initialized = True
            logger.info(f"舵机已初始化 (Pin: {self._pin}, 初始角度: {self._current_angle})")
            return True
            
        except ImportError:
            logger.error("RPi.GPIO未安装")
            return False
        except Exception as e:
            logger.error(f"舵机初始化失败: {e}")
            return False
    
    async def move_to(self, target_angle: float, duration: float = 0.5) -> bool:
        """平滑移动到目标角度
        
        Args:
            target_angle: 目标角度 (0-180)
            duration: 移动时间（秒）
        
        Returns:
            是否成功
        """
        # 限制角度范围
        target_angle = max(self._min_angle, min(self._max_angle, target_angle))
        
        if not self._initialized:
            await self.initialize()
        
        try:
            # 计算插值步骤
            steps = int(duration * 20)  # 20步/秒
            if steps < 1:
                steps = 1
            
            # 线性插值
            for i in range(steps + 1):
                angle = self._current_angle + (target_angle - self._current_angle) * (i / steps)
                await self._move_to_raw(angle)
                await asyncio.sleep(duration / steps)
            
            self._current_angle = target_angle
            logger.debug(f"舵机移动到: {target_angle}°")
            return True
            
        except Exception as e:
            logger.error(f"舵机移动失败: {e}")
            return False
    
    async def _move_to_raw(self, angle: float) -> bool:
        """直接设置舵机角度（无插值）
        
        Args:
            angle: 角度 (0-180)
        
        Returns:
            是否成功
        """
        if not self._servo:
            return False
        
        try:
            # 转换角度到占空比 (50Hz, 0.5ms-2.5ms)
            duty = 2.0 + (angle / 180.0) * 10.0
            self._servo.ChangeDutyCycle(duty)
            await asyncio.sleep(0.05)  # 等待舵机响应
            self._servo.ChangeDutyCycle(0)  # 停止PWM减少抖动
            return True
        except Exception as e:
            logger.error(f"舵机设置失败: {e}")
            return False
    
    async def sweep(self, start: float = 0, end: float = 180, speed: float = 1.0) -> None:
        """扫摆运动
        
        Args:
            start: 起始角度
            end: 结束角度
            speed: 速度（度/秒）
        """
        duration = abs(end - start) / speed
        
        await self.move_to(start, 0.1)
        await self.move_to(end, duration)
        await self.move_to(start, duration)
    
    async def nod(self, count: int = 2, angle: float = 30) -> None:
        """点头动作
        
        Args:
            count: 点头次数
            angle: 点头角度
        """
        center = self._current_angle
        for _ in range(count):
            await self.move_to(center - angle, 0.3)
            await self.move_to(center + angle, 0.3)
        await self.move_to(center, 0.2)
    
    async def shake(self, count: int = 2, angle: float = 20) -> None:
        """摇头动作
        
        Args:
            count: 摇头次数
            angle: 摇头角度
        """
        center = self._current_angle
        for _ in range(count):
            await self.move_to(center - angle, 0.2)
            await self.move_to(center + angle, 0.2)
        await self.move_to(center, 0.2)
    
    def get_current_angle(self) -> float:
        """获取当前角度
        
        Returns:
            当前角度
        """
        return self._current_angle
    
    async def release(self) -> None:
        """释放舵机资源"""
        if self._servo:
            self._servo.stop()
            self._servo = None
        
        try:
            import RPi.GPIO as GPIO
            GPIO.cleanup(self._pin)
        except:
            pass
        
        self._initialized = False
        logger.info("舵机资源已释放")
    
    def get_stats(self) -> Dict[str, Any]:
        """获取舵机统计信息
        
        Returns:
            统计信息字典
        """
        return {
            "initialized": self._initialized,
            "pin": self._pin,
            "current_angle": self._current_angle,
            "min_angle": self._min_angle,
            "max_angle": self._max_angle
        }
