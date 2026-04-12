"""主大脑协调器 - AI大脑核心

协调感知、认知、表达三层架构，实现完整的AI交互流程。

使用示例:
    >>> brain = PCBrain(config)
    >>> await brain.start()
"""

from typing import Dict, Any, Optional
import logging
import asyncio
import os
import sys

# 添加src目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from core.event_bus import EventBus
from core.state_manager import StateManager
from cognition.memory_system import MemorySystem
from cognition.emotion_engine import EmotionEngine
from cognition.ai_responder import AIResponder
from perception.stt_engine import STTEngine
from perception.vision_engine import VisionEngine
from perception.sensor_manager import SensorManager

logger = logging.getLogger(__name__)


class PCBrain:
    """PC大脑 - AI大脑核心协调器

    特性:
    - 三层架构协调
    - 事件驱动
    - 状态管理
    - 完整交互流程

    Attributes:
        config: 配置字典
        event_bus: 事件总线
        state: 状态管理器
        memory: 记忆系统
        emotion: 情绪引擎
        stt: 语音识别引擎
        vision: 视觉引擎
        sensors: 传感器管理器
        tts: TTS引擎
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        """初始化PC大脑

        Args:
            config: 配置字典
        """
        self.config = config or {}
        logger.info("🧠 PCBrain初始化开始...")

        # 核心组件
        self.event_bus = EventBus()
        self.state = StateManager(self.config.get("state", {}))
        self.memory = MemorySystem(self.config.get("memory", {}))
        self.emotion = EmotionEngine(self.config.get("emotion", {}))
        self.ai = AIResponder(self.config.get("ai", {}))

        # 感知层
        self.stt = STTEngine(self.config.get("stt", {}))
        self.vision = VisionEngine(self.config.get("vision", {}))
        
        # 传感器管理器 - 处理配置格式（列表或字典）
        sensors_config = self.config.get("sensors", {})
        if isinstance(sensors_config, list):
            # 如果配置是列表，包装成字典
            sensors_config = {"sensors": sensors_config}
        self.sensors = SensorManager(sensors_config)

        # 表达层
        self.tts_engine = None

        # 注册事件处理
        self._register_event_handlers()

        logger.info("🧠 PCBrain初始化完成")
    
    def _register_event_handlers(self) -> None:
        """注册事件处理器"""
        
        @self.event_bus.on("voice_input")
        async def on_voice_input(data):
            """处理语音输入"""
            text = data.get("text", "")
            logger.info(f"🎤 收到语音输入: {text}")
            
            # 更新情绪
            await self.emotion.update("VOICE_DETECTED", intensity=0.5)
            
            # 检索记忆
            memories = self.memory.recall(text, k=3)
            
            # 存储新记忆
            self.memory.store(text, {"category": "event", "type": "voice_input"})
            
            # 触发响应生成
            await self.event_bus.emit("generate_response", {
                "text": text,
                "memories": memories,
                "emotion": self.emotion.get_state()
            })
        
        @self.event_bus.on("face_detected")
        async def on_face_detected(data):
            """处理人脸检测"""
            logger.info(f"👤 检测到人脸")
            
            await self.emotion.update("FACE_FOUND", intensity=0.5)
            
            self.memory.store(
                f"检测到人脸: {data.get('face_id', 'unknown')}",
                {"category": "event", "type": "face_detection"}
            )
        
        @self.event_bus.on("generate_response")
        async def on_generate_response(data):
            """生成响应"""
            text = data.get("text", "")
            memories = data.get("memories", [])
            emotion_state = data.get("emotion", {})

            # 获取当前情绪名称
            emotion_name = emotion_state.get("emotion", "curious")

            # 使用 AI 生成回复
            response = await self.ai.generate(
                user_input=text,
                memories=memories,
                emotion=emotion_name
            )

            # 存储对话到记忆
            self.memory.store(
                f"用户说: {text}",
                {"category": "event", "type": "conversation"}
            )
            self.memory.store(
                f"AI回复: {response[:50]}",
                {"category": "event", "type": "ai_response"}
            )

            # 语音播报
            await self.event_bus.emit("speak", {
                "text": response,
                "emotion": emotion_name
            })
        
        @self.event_bus.on("speak")
        async def on_speak(data):
            """处理语音播报"""
            text = data.get("text", "")
            emotion = data.get("emotion")
            
            logger.info(f"🗣️  语音播报: {text}")
            
            # 调用TTS（如果已初始化）
            if self.tts_engine:
                await self.tts_engine.speak(text, emotion)
    
    async def initialize(self) -> bool:
        """初始化所有模块

        Returns:
            是否初始化成功
        """
        logger.info("🚀 开始初始化PC Brain...")

        try:
            # 更新状态
            self.state.update_state("status", "initializing")

            # 初始化感知层
            logger.info("📡 初始化感知层...")
            
            # STT引擎
            stt_ready = await self.stt.initialize()
            if stt_ready:
                self.state.update_module_status("stt", "ready")
                logger.info("✅ STT引擎就绪")
            else:
                self.state.update_module_status("stt", "error")
                logger.warning("⚠️ STT引擎初始化失败")

            # 视觉引擎
            vision_ready = await self.vision.initialize()
            if vision_ready:
                self.state.update_module_status("vision", "ready")
                logger.info("✅ 视觉引擎就绪")
            else:
                self.state.update_module_status("vision", "error")
                logger.warning("⚠️ 视觉引擎初始化失败")

            # 传感器管理器
            sensors_ready = await self.sensors.initialize()
            if sensors_ready:
                self.state.update_module_status("sensors", "ready")
                logger.info("✅ 传感器管理器就绪")
            else:
                self.state.update_module_status("sensors", "error")
                logger.warning("⚠️ 传感器管理器初始化失败（可能没有配置传感器）")

            # 初始化认知层
            self.state.update_module_status("memory", "ready")
            self.state.update_module_status("emotion", "ready")
            
            # 初始化 AI 响应生成器
            ai_ready = await self.ai.initialize()
            if ai_ready:
                self.state.update_module_status("ai", "ready")
                logger.info("✅ AI 模型就绪")
            else:
                self.state.update_module_status("ai", "error")
                logger.warning("⚠️ AI 模型初始化失败，将使用本地模板回复")
            
            logger.info("✅ 认知层就绪")

            # 初始化表达层 - TTS
            from expression.tts_engine import TTSEngine
            self.tts_engine = TTSEngine(self.config.get("tts", {}))
            tts_ready = await self.tts_engine.initialize()

            if tts_ready:
                self.state.update_module_status("tts", "ready")
                logger.info("✅ TTS引擎就绪")
            else:
                self.state.update_module_status("tts", "error")
                logger.warning("⚠️ TTS引擎初始化失败")

            # 标记就绪
            self.state.update_state("status", "ready")

            logger.info("✅ PC Brain初始化完成！")
            return True

        except Exception as e:
            logger.error(f"❌ 初始化失败: {e}")
            self.state.update_state("status", "error")
            self.state.record_error("initialization", str(e))
            return False
    
    async def start(self) -> None:
        """启动PC大脑"""
        logger.info("🧠 PC Brain启动中...")

        # 如果已经初始化过，跳过
        if self.state.get_state("status") == "ready":
            logger.info("⏭️ 已初始化，跳过重复初始化")
        else:
            # 初始化
            if not await self.initialize():
                logger.error("初始化失败，无法启动")
                return

        # 标记运行状态
        self.state.update_state("status", "running")

        logger.info("🧠 PC Brain已就绪，等待输入...")

        # 主循环（使用 graceful shutdown 标志）
        self._running = True
        save_counter = 0
        loop_interval = self.config.get("loop_interval", 5)  # 可配置的循环间隔
        save_interval = self.config.get("save_interval", 60)  # 可配置的保存间隔
        save_cycle = max(1, save_interval // loop_interval)  # 计算保存周期，至少为1

        try:
            while self._running and self.state.get_state("status") == "running":
                try:
                    # 情绪衰减
                    self.emotion.decay()

                    # 状态保存（按配置的间隔）
                    save_counter += 1
                    if save_counter % save_cycle == 0:
                        self.state.save_state("data/state.json")
                        logger.debug("状态已自动保存")

                    # 等待配置的间隔时间
                    await asyncio.sleep(loop_interval)

                except Exception as e:
                    # 主循环内部异常不应导致系统退出
                    logger.error(f"主循环异常: {e}")
                    logger.exception("详细错误信息:")
                    # 继续运行，不退出循环
                    await asyncio.sleep(1)  # 短暂等待后继续

        except asyncio.CancelledError:
            logger.info("主循环被取消")
        except KeyboardInterrupt:
            logger.info("收到停止信号")
        except Exception as e:
            logger.error(f"主循环被中断: {e}")
        finally:
            self._running = False
            await self.shutdown()

    async def stop(self) -> None:
        """优雅停止PC大脑（graceful shutdown）"""
        logger.info("🛑 收到停止请求...")
        self._running = False
        self.state.update_state("status", "shutting_down")
    
    async def shutdown(self) -> None:
        """关闭PC大脑"""
        logger.info("👋 PC Brain关闭中...")

        self.state.update_state("status", "shutting_down")

        # 关闭感知层
        logger.info("📡 关闭感知层...")
        if self.stt:
            try:
                await self.stt.close() if hasattr(self.stt, 'close') else None
            except Exception as e:
                logger.error(f"关闭STT引擎失败: {e}")
        
        if self.vision:
            try:
                await self.vision.release()
            except Exception as e:
                logger.error(f"关闭视觉引擎失败: {e}")
        
        if self.sensors:
            try:
                await self.sensors.close_all()
            except Exception as e:
                logger.error(f"关闭传感器管理器失败: {e}")

        # 关闭认知层
        logger.info("🧠 关闭认知层...")
        if self.memory:
            try:
                self.memory._save_to_disk()
            except Exception as e:
                logger.error(f"保存记忆失败: {e}")
        
        if self.emotion:
            try:
                self.emotion.reset()
            except Exception as e:
                logger.error(f"重置情绪引擎失败: {e}")

        # 关闭表达层
        logger.info("🗣️ 关闭表达层...")
        if self.tts_engine:
            try:
                await self.tts_engine.close() if hasattr(self.tts_engine, 'close') else None
            except Exception as e:
                logger.error(f"关闭TTS引擎失败: {e}")

        # 关闭事件总线
        if self.event_bus:
            try:
                self.event_bus.clear_history()
            except Exception as e:
                logger.error(f"清理事件总线失败: {e}")

        # 保存状态
        logger.info("💾 保存系统状态...")
        try:
            self.state.save_state("data/state.json")
        except Exception as e:
            logger.error(f"保存状态失败: {e}")

        self.state.update_state("status", "stopped")
        logger.info("✅ PC Brain已关闭")
    
    def get_status(self) -> Dict[str, Any]:
        """获取系统状态

        Returns:
            状态信息字典
        """
        return {
            "state": self.state.get_state(),
            "emotion": self.emotion.get_state(),
            "memory": self.memory.get_stats(),
            "perception": {
                "stt": self.stt.get_stats() if self.stt else None,
                "vision": self.vision.get_stats() if self.vision else None,
                "sensors": self.sensors.get_stats() if self.sensors else None
            },
            "expression": {
                "tts": self.tts_engine.get_stats() if self.tts_engine else None
            }
        }
