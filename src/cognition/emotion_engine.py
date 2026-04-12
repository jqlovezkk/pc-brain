"""情绪引擎模块 - 管理AI情感和状态转换

负责:
- 维护当前情绪状态
- 根据事件更新情绪
- 提供情绪衰减机制

使用示例:
    >>> emotion = EmotionEngine(config)
    >>> result = await emotion.update("FACE_FOUND", 0.5)
    >>> print(result["valence"])  # 0.8
"""

from typing import Dict, Any, Optional
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class EmotionEngine:
    """情绪引擎 - 管理AI情感和状态转换
    
    基于Russell情感环模型，使用愉悦度(valence)和唤醒度(arousal)
    二维情感空间。
    
    Attributes:
        _valence: 愉悦度 (-1.0 到 1.0)
        _arousal: 唤醒度 (0.0 到 1.0)
        _config: 情绪配置字典
        _emotion_map: 事件到情绪的映射
    """
    
    # 情感名称映射
    EMOTION_NAMES = {
        (0.5, 0.8): "excited",     # 高唤醒+积极
        (0.5, 0.5): "happy",       # 中唤醒+积极
        (0.5, 0.2): "calm",        # 低唤醒+积极
        (-0.5, 0.8): "angry",      # 高唤醒+消极
        (-0.5, 0.5): "sad",        # 中唤醒+消极
        (-0.5, 0.2): "sleepy",     # 低唤醒+消极
        (0.0, 0.5): "curious",     # 中性
    }
    
    # 事件情绪映射
    EVENT_EMOTION_MAP = {
        "FACE_FOUND": {"valence_delta": 0.3, "arousal_delta": 0.2},
        "VOICE_DETECTED": {"valence_delta": 0.2, "arousal_delta": 0.3},
        "TARGET_DETECTED": {"valence_delta": 0.2, "arousal_delta": 0.4},
        "INTERACTION_SUCCESS": {"valence_delta": 0.3, "arousal_delta": 0.2},
        "LONG_SILENCE": {"valence_delta": -0.1, "arousal_delta": -0.2},
        "ERROR_OCCURRED": {"valence_delta": -0.3, "arousal_delta": 0.3},
    }
    
    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        """初始化情绪引擎

        Args:
            config: 情绪配置字典
        """
        self._config = config or {}
        self._valence: float = 0.5  # 默认中性愉悦度
        self._arousal: float = 0.5  # 默认中性唤醒度
        self._decay_rate: float = self._config.get("decay_rate", 0.01)
        self._emotion_history: list = []  # 情绪历史记录
        self._last_emotion: str = ""  # 上次情绪（用于检测转换）
        self._emotion_stability: float = 1.0  # 情绪稳定性（0-1，越高越稳定）

        logger.info(f"EmotionEngine初始化完成，初始情绪: {self._get_current_emotion()}")
    
    async def update(self, event_type: str, intensity: float = 1.0) -> Dict[str, float]:
        """根据事件更新情绪状态

        Args:
            event_type: 事件类型
            intensity: 事件强度 (0.0 到 1.0)

        Returns:
            包含valence和arousal的字典

        Raises:
            ValueError: 当事件类型无效时
        """
        # 获取事件对应的情绪变化
        emotion_delta = self.EVENT_EMOTION_MAP.get(event_type)
        if emotion_delta is None:
            logger.debug(f"未知事件类型: {event_type}，使用默认值")
            emotion_delta = {"valence_delta": 0.0, "arousal_delta": 0.1}

        # 应用强度因子
        valence_change = emotion_delta["valence_delta"] * intensity
        arousal_change = emotion_delta["arousal_delta"] * intensity

        # 更新情绪
        old_valence = self._valence
        old_arousal = self._arousal

        self._valence = max(-1.0, min(1.0, self._valence + valence_change))
        self._arousal = max(0.0, min(1.0, self._arousal + arousal_change))

        old_emotion = self._valence_arousal_to_emotion(old_valence, old_arousal)
        new_emotion = self._get_current_emotion()

        # 检测情绪转换
        emotion_switched = old_emotion != new_emotion
        if emotion_switched:
            logger.info(f"🎭 情绪转换: {old_emotion} → {new_emotion}")

        # 记录历史
        self._emotion_history.append({
            "emotion": new_emotion,
            "valence": round(self._valence, 3),
            "arousal": round(self._arousal, 3),
            "event": event_type,
            "intensity": intensity,
            "timestamp": datetime.now().isoformat(),
            "switched": emotion_switched
        })

        # 限制历史记录
        if len(self._emotion_history) > 200:
            self._emotion_history = self._emotion_history[-100:]

        # 计算情绪稳定性（最近 10 次转换中相同情绪的比例）
        recent_switches = [h for h in self._emotion_history[-20:] if h.get("switched")]
        if len(recent_switches) > 0:
            self._emotion_stability = 1.0 - (len(recent_switches) / 20.0)
        else:
            self._emotion_stability = min(1.0, self._emotion_stability + 0.05)

        self._last_emotion = new_emotion

        logger.info(f"情绪更新: {event_type} | {old_emotion} -> {new_emotion}")
        logger.debug(f"Valence: {old_valence:.2f} -> {self._valence:.2f}")
        logger.debug(f"Arousal: {old_arousal:.2f} -> {self._arousal:.2f}")

        return {
            "valence": self._valence,
            "arousal": self._arousal,
            "emotion": new_emotion,
            "switched": emotion_switched
        }
    
    def decay(self, rate: Optional[float] = None) -> Dict[str, float]:
        """情绪自然衰减
        
        Args:
            rate: 衰减率（默认使用配置值）
        
        Returns:
            衰减后的情绪状态
        """
        if rate is None:
            rate = self._decay_rate
        
        # 向中性衰减
        self._valence = self._valence * (1 - rate)
        self._arousal = self._arousal * (1 - rate) + 0.5 * rate
        
        return {
            "valence": self._valence,
            "arousal": self._arousal,
            "emotion": self._get_current_emotion()
        }
    
    def get_state(self) -> Dict[str, Any]:
        """获取当前情绪状态

        Returns:
            情绪状态字典
        """
        return {
            "valence": self._valence,
            "arousal": self._arousal,
            "emotion": self._get_current_emotion(),
            "intensity": abs(self._valence - 0.5) * 2,  # 0-1强度
            "stability": self._emotion_stability,
            "history_length": len(self._emotion_history)
        }
    
    def _get_current_emotion(self) -> str:
        """根据valence和arousal获取情感名称
        
        Returns:
            情感名称
        """
        return self._valence_arousal_to_emotion(self._valence, self._arousal)
    
    @staticmethod
    def _valence_arousal_to_emotion(valence: float, arousal: float) -> str:
        """将valence和arousal映射到情感名称
        
        Args:
            valence: 愉悦度 (-1.0 到 1.0)
            arousal: 唤醒度 (0.0 到 1.0)
        
        Returns:
            情感名称
        """
        # 简化版情感环
        if valence > 0.2:
            if arousal > 0.7:
                return "excited"
            elif arousal > 0.3:
                return "happy"
            else:
                return "calm"
        elif valence < -0.2:
            if arousal > 0.7:
                return "angry"
            elif arousal > 0.3:
                return "sad"
            else:
                return "sleepy"
        else:
            return "curious"
    
    def get_emotion_color(self) -> str:
        """获取情绪对应的RGB颜色
        
        Returns:
            RGB颜色字符串
        """
        emotion = self._get_current_emotion()
        color_map = {
            "happy": "#FFD700",      # 金色
            "excited": "#FF00FF",    # 紫色
            "calm": "#00FF00",       # 绿色
            "curious": "#00FFFF",    # 青色
            "sad": "#0064FF",        # 蓝色
            "angry": "#FF0000",      # 红色
            "sleepy": "#646464",     # 灰色
        }
        return color_map.get(emotion, "#808080")
    
    def reset(self) -> None:
        """重置情绪到中性状态"""
        self._valence = 0.5
        self._arousal = 0.5
        self._emotion_history.clear()
        self._last_emotion = ""
        self._emotion_stability = 1.0
        logger.info("情绪已重置为中性")

    def get_emotion_history(self, count: int = 10) -> list:
        """获取最近的情绪历史

        Args:
            count: 返回记录数

        Returns:
            情绪历史记录列表
        """
        return self._emotion_history[-count:]
    
    def get_stats(self) -> Dict[str, Any]:
        """获取情绪统计信息
        
        Returns:
            统计信息字典
        """
        return {
            "current_emotion": self._get_current_emotion(),
            "valence": self._valence,
            "arousal": self._arousal,
            "emotion_color": self.get_emotion_color()
        }
