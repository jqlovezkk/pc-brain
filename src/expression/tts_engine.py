"""TTS引擎模块 - 语音合成

支持多种TTS引擎:
- Kokoro-82M (离线轻量级)
- Edge-TTS (在线高质量)
- pyttsx3 (离线降级)

使用示例:
    >>> tts = TTSEngine(config)
    >>> await tts.speak("你好，我是AI助手")
"""

from typing import Dict, Any, Optional
import logging
import asyncio
import os
import tempfile

logger = logging.getLogger(__name__)


class TTSEngine:
    """TTS引擎 - 语音合成
    
    特性:
    - 多引擎支持
    - 自动降级
    - 情感控制
    
    Attributes:
        _config: TTS配置
        _primary_engine: 主引擎名称
        _current_engine: 当前使用的引擎
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        """初始化TTS引擎
        
        Args:
            config: TTS配置字典
        """
        self._config = config or {}
        self._primary_engine = self._config.get("primary", "kokoro")
        self._current_engine = None
        self._voice = self._config.get("voice", "zh-CN-XiaoxiaoNeural")
        self._rate = self._config.get("rate", "+10%")
        self._initialized = False
        
        # 引擎实例
        self._kokoro = None
        self._edge_tts = None
        self._pyttsx3 = None
        
        logger.info(f"TTSEngine初始化完成，主引擎: {self._primary_engine}")
    
    async def initialize(self) -> bool:
        """初始化TTS引擎
        
        Returns:
            是否初始化成功
        """
        # 尝试初始化主引擎
        if self._primary_engine == "kokoro":
            self._initialized = await self._init_kokoro()
        elif self._primary_engine == "edge_tts":
            self._initialized = await self._init_edge_tts()
        else:
            self._initialized = self._init_pyttsx3()
        
        if self._initialized:
            self._current_engine = self._primary_engine
            logger.info(f"TTS引擎初始化成功: {self._current_engine}")
        else:
            # 降级到pyttsx3
            self._initialized = self._init_pyttsx3()
            if self._initialized:
                self._current_engine = "pyttsx3"
                logger.warning("Kokoro初始化失败，降级到pyttsx3")
        
        return self._initialized
    
    async def speak(self, text: str, emotion: Optional[str] = None) -> bool:
        """语音合成并播放
        
        Args:
            text: 要合成的文本
            emotion: 情感类型（可选）
        
        Returns:
            是否成功
        """
        if not text or not text.strip():
            logger.warning("尝试合成空文本")
            return False
        
        if not self._initialized:
            await self.initialize()
        
        try:
            if self._current_engine == "kokoro":
                return await self._speak_kokoro(text, emotion)
            elif self._current_engine == "edge_tts":
                return await self._speak_edge_tts(text, emotion)
            else:
                return self._speak_pyttsx3(text)
        except Exception as e:
            logger.error(f"TTS合成失败: {e}")
            # 尝试降级
            return await self._fallback_speak(text)
    
    async def _init_kokoro(self) -> bool:
        """初始化Kokoro引擎"""
        try:
            from kokoro import KPipeline
            
            model_path = self._config.get(
                "kokoro_model", 
                "models/kokoro-v1.1_zh.pth"
            )
            
            if not os.path.exists(model_path):
                logger.warning(f"Kokoro模型不存在: {model_path}")
                return False
            
            self._kokoro = KPipeline(lang_code="zh")
            self._kokoro.load_model(model_path)
            
            logger.info("Kokoro引擎初始化成功")
            return True
        except Exception as e:
            logger.error(f"Kokoro初始化失败: {e}")
            return False
    
    async def _init_edge_tts(self) -> bool:
        """初始化Edge-TTS引擎"""
        try:
            import edge_tts
            self._edge_tts = edge_tts
            logger.info("Edge-TTS引擎初始化成功")
            return True
        except Exception as e:
            logger.error(f"Edge-TTS初始化失败: {e}")
            return False
    
    def _init_pyttsx3(self) -> bool:
        """初始化pyttsx3引擎"""
        try:
            import pyttsx3
            self._pyttsx3 = pyttsx3.init()
            self._pyttsx3.setProperty('rate', 180)
            self._pyttsx3.setProperty('volume', 1.0)
            logger.info("pyttsx3引擎初始化成功")
            return True
        except Exception as e:
            logger.error(f"pyttsx3初始化失败: {e}")
            return False
    
    async def _speak_kokoro(self, text: str, 
                            emotion: Optional[str] = None) -> bool:
        """使用Kokoro合成语音"""
        try:
            import sounddevice as sd
            
            audio = self._kokoro.generate(text)
            sd.play(audio, 24000)
            sd.wait()
            return True
        except Exception as e:
            logger.error(f"Kokoro合成失败: {e}")
            return False
    
    async def _speak_edge_tts(self, text: str,
                              emotion: Optional[str] = None) -> bool:
        """使用Edge-TTS合成语音"""
        temp_file = None
        try:
            import edge_tts
            import pygame

            # 使用 tempfile 生成唯一的临时文件名，避免并发冲突
            with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as f:
                temp_file = f.name

            communicate = edge_tts.Communicate(
                text,
                self._voice,
                rate=self._rate
            )
            await communicate.save(temp_file)

            # 播放
            pygame.mixer.init()
            pygame.mixer.music.load(temp_file)
            pygame.mixer.music.play()
            while pygame.mixer.music.get_busy():
                pygame.time.Clock().tick(10)
            pygame.mixer.quit()

            return True
        except Exception as e:
            logger.error(f"Edge-TTS合成失败: {e}")
            return False
        finally:
            # 确保清理临时文件
            if temp_file and os.path.exists(temp_file):
                try:
                    os.remove(temp_file)
                except Exception as e:
                    logger.warning(f"清理临时文件失败: {e}")
    
    def _speak_pyttsx3(self, text: str) -> bool:
        """使用pyttsx3合成语音"""
        try:
            self._pyttsx3.say(text)
            self._pyttsx3.runAndWait()
            return True
        except Exception as e:
            logger.error(f"pyttsx3合成失败: {e}")
            return False
    
    async def _fallback_speak(self, text: str) -> bool:
        """降级方案"""
        logger.warning("TTS降级到pyttsx3")
        if self._pyttsx3 is None:
            self._init_pyttsx3()
        
        if self._pyttsx3:
            self._current_engine = "pyttsx3"
            return self._speak_pyttsx3(text)
        
        # 最终降级：打印文本
        logger.info(f"[TTS降级] {text}")
        return True
    
    def get_stats(self) -> Dict[str, Any]:
        """获取TTS统计信息
        
        Returns:
            统计信息字典
        """
        return {
            "initialized": self._initialized,
            "current_engine": self._current_engine,
            "primary_engine": self._primary_engine,
            "voice": self._voice
        }
