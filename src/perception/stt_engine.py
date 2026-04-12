"""STT引擎模块 - 语音识别

支持多种STT引擎:
- Sherpa-ONNX (离线快速)
- Whisper (高准确率)
- 云端API (备选)

使用示例:
    >>> stt = STTEngine(config)
    >>> await stt.initialize()
    >>> text = await stt.recognize("audio.wav")
"""

from typing import Dict, Any, Optional
import logging
import asyncio
import os

logger = logging.getLogger(__name__)


class STTEngine:
    """STT引擎 - 语音识别
    
    特性:
    - 多引擎支持
    - 自动降级
    - 实时流式识别
    
    Attributes:
        _config: STT配置
        _primary_engine: 主引擎名称
        _current_engine: 当前使用的引擎
        _recognizer: 识别器实例
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        """初始化STT引擎
        
        Args:
            config: STT配置字典
        """
        self._config = config or {}
        self._primary_engine = self._config.get("primary", "sherpa_onnx")
        self._current_engine = None
        self._recognizer = None
        self._initialized = False
        
        logger.info(f"STTEngine初始化完成，主引擎: {self._primary_engine}")
    
    async def initialize(self) -> bool:
        """初始化STT引擎
        
        Returns:
            是否初始化成功
        """
        # 尝试初始化主引擎
        if self._primary_engine == "sherpa_onnx":
            self._initialized = await self._init_sherpa_onnx()
        elif self._primary_engine == "whisper":
            self._initialized = await self._init_whisper()
        else:
            self._initialized = False
        
        if self._initialized:
            self._current_engine = self._primary_engine
            logger.info(f"STT引擎初始化成功: {self._current_engine}")
        else:
            logger.warning(f"{self._primary_engine}初始化失败")
            self._current_engine = None
        
        return self._initialized
    
    async def _init_sherpa_onnx(self) -> bool:
        """初始化Sherpa-ONNX引擎"""
        try:
            import sherpa_onnx

            model_path = self._config.get(
                "sherpa_model_path",
                "models/sherpa-onnx-sense-voice"
            )

            if not os.path.exists(model_path):
                logger.warning(f"Sherpa-ONNX模型不存在: {model_path}")
                logger.info("运行以下命令下载模型:")
                logger.info("   scripts\\download_stt_model.bat")
                logger.info(f"   或手动下载: https://huggingface.co/csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2025-09-09")
                return False

            # 查找模型文件（支持 model.onnx 和 model.int8.onnx）
            model_file = None
            for candidate in ["model.onnx", "model.int8.onnx"]:
                if os.path.exists(os.path.join(model_path, candidate)):
                    model_file = os.path.join(model_path, candidate)
                    break

            if not model_file:
                logger.error(f"模型文件不存在: {model_path}/model.onnx 或 model.int8.onnx")
                logger.info("请运行 scripts\\download_stt_model.bat 重新下载模型")
                return False

            # 创建识别器
            self._recognizer = sherpa_onnx.OfflineRecognizer.from_sense_voice(
                model=model_file,
                tokens=f"{model_path}/tokens.txt",
                num_threads=self._config.get("threads", 2),
                use_itn=True,
            )

            logger.info("✅ Sherpa-ONNX引擎初始化成功")
            return True
        except ImportError:
            logger.error("sherpa-onnx未安装，请运行: pip install sherpa-onnx")
            return False
        except Exception as e:
            logger.error(f"Sherpa-ONNX初始化失败: {e}")
            return False
    
    async def _init_whisper(self) -> bool:
        """初始化Whisper引擎"""
        try:
            from faster_whisper import WhisperModel
            
            model_size = self._config.get("whisper_model", "base")
            
            self._recognizer = WhisperModel(
                model_size,
                device="cpu",
                compute_type="int8"
            )
            
            logger.info(f"Whisper引擎初始化成功 (模型: {model_size})")
            return True
        except ImportError:
            logger.error("faster-whisper未安装，请运行: pip install faster-whisper")
            return False
        except Exception as e:
            logger.error(f"Whisper初始化失败: {e}")
            return False
    
    async def recognize(self, audio_path: str) -> Optional[str]:
        """识别音频文件
        
        Args:
            audio_path: 音频文件路径
        
        Returns:
            识别结果文本，失败返回None
        """
        if not os.path.exists(audio_path):
            logger.error(f"音频文件不存在: {audio_path}")
            return None
        
        if not self._initialized:
            await self.initialize()
        
        if not self._recognizer:
            logger.error("STT识别器未初始化")
            return None
        
        try:
            if self._current_engine == "sherpa_onnx":
                return await self._recognize_sherpa(audio_path)
            elif self._current_engine == "whisper":
                return await self._recognize_whisper(audio_path)
            else:
                logger.error("没有可用的STT引擎")
                return None
        except Exception as e:
            logger.error(f"STT识别失败: {e}")
            return None
    
    async def _recognize_sherpa(self, audio_path: str) -> Optional[str]:
        """使用Sherpa-ONNX识别"""
        try:
            import wave
            
            # 读取音频文件
            with wave.open(audio_path, 'rb') as wf:
                sample_rate = wf.getframerate()
                frames = wf.readframes(wf.getnframes())
                # 转换为float32
                import numpy as np
                audio_data = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
            
            # 创建识别流
            stream = self._recognizer.create_stream()
            stream.accept_waveform(sample_rate, audio_data)
            self._recognizer.decode_stream(stream)
            
            result = stream.result.text.strip()
            logger.info(f"Sherpa-ONNX识别结果: {result}")
            return result if result else None
        except Exception as e:
            logger.error(f"Sherpa-ONNX识别失败: {e}")
            return None
    
    async def _recognize_whisper(self, audio_path: str) -> Optional[str]:
        """使用Whisper识别"""
        try:
            segments, info = self._recognizer.transcribe(
                audio_path,
                language="zh",
                beam_size=5
            )
            
            text = "".join([seg.text for seg in segments]).strip()
            logger.info(f"Whisper识别结果: {text}")
            return text if text else None
        except Exception as e:
            logger.error(f"Whisper识别失败: {e}")
            return None
    
    async def start_listening(self, callback) -> None:
        """开始实时监听（流式识别）
        
        Args:
            callback: 识别结果回调函数 async def callback(text: str)
        """
        logger.info("开始实时语音监听...")
        
        try:
            import pyaudio
            import numpy as np
            
            # 音频参数
            sample_rate = 16000
            chunk_size = 1024
            
            # 初始化音频输入
            audio = pyaudio.PyAudio()
            stream = audio.open(
                format=pyaudio.paInt16,
                channels=1,
                rate=sample_rate,
                input=True,
                frames_per_buffer=chunk_size
            )
            
            logger.info("麦克风已就绪，开始监听...")
            
            audio_buffer = []
            is_recording = False
            
            while True:
                # 读取音频数据
                data = stream.read(chunk_size, exception_on_overflow=False)
                audio_data = np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0
                
                # 简单的VAD（语音活动检测）
                energy = np.sum(audio_data ** 2) / len(audio_data)
                
                if energy > 0.01:  # 阈值
                    if not is_recording:
                        logger.debug("检测到语音...")
                        is_recording = True
                    audio_buffer.extend(audio_data.tolist())
                elif is_recording:
                    # 语音结束，开始识别
                    if len(audio_buffer) > sample_rate * 0.5:  # 至少0.5秒
                        audio_np = np.array(audio_buffer, dtype=np.float32)
                        
                        # 保存临时文件并识别
                        temp_file = "temp_audio.wav"
                        import wave
                        with wave.open(temp_file, 'wb') as wf:
                            wf.setnchannels(1)
                            wf.setsampwidth(2)
                            wf.setframerate(sample_rate)
                            wf.writeframes((audio_np * 32768).astype(np.int16).tobytes())
                        
                        result = await self.recognize(temp_file)
                        if result:
                            await callback(result)
                        
                        # 清理
                        if os.path.exists(temp_file):
                            os.remove(temp_file)
                    
                    audio_buffer = []
                    is_recording = False
                
                # 小延迟
                await asyncio.sleep(0.01)
                
        except KeyboardInterrupt:
            logger.info("停止语音监听")
        except Exception as e:
            logger.error(f"语音监听错误: {e}")
        finally:
            if 'stream' in locals():
                stream.stop_stream()
                stream.close()
            if 'audio' in locals():
                audio.terminate()
    
    def get_stats(self) -> Dict[str, Any]:
        """获取STT统计信息
        
        Returns:
            统计信息字典
        """
        return {
            "initialized": self._initialized,
            "current_engine": self._current_engine,
            "primary_engine": self._primary_engine,
            "recognizer_ready": self._recognizer is not None
        }
