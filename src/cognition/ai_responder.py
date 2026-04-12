"""AI 响应生成器 - 使用大语言模型生成智能回复

支持:
- 通义千问 API (Qwen)
- 结合记忆和情绪生成个性化回复
- 流式输出

使用示例:
    >>> ai = AIResponder(config)
    >>> response = await ai.generate("你好", memories=[], emotion="happy")
"""

from typing import Dict, Any, Optional, List
import logging
import os
import json

logger = logging.getLogger(__name__)


class AIResponder:
    """AI 响应生成器 - 使用大语言模型
    
    特性:
    - 通义千问 API
    - 个性化回复（基于记忆和情绪）
    - 上下文感知
    
    Attributes:
        _config: AI 配置
        _api_key: API 密钥
        _model: 模型名称
        _system_prompt: 系统提示词
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        """初始化 AI 响应生成器
        
        Args:
            config: AI 配置字典
        """
        self._config = config or {}
        self._api_key = self._config.get("api_key") or os.getenv("DASHSCOPE_API_KEY")
        self._model = self._config.get("model", "qwen-turbo")
        self._initialized = False
        
        # 构建系统提示词
        self._system_prompt = self._build_system_prompt()
        
        logger.info(f"AIResponder 初始化完成，模型：{self._model}")
    
    def _build_system_prompt(self) -> str:
        """构建系统提示词"""
        personality = self._config.get("personality", {})
        
        # 根据人格配置构建提示词
        tone = "友好亲切"
        if personality.get("extraversion", 0.5) > 0.7:
            tone = "活泼热情"
        elif personality.get("extraversion", 0.5) < 0.4:
            tone = "安静温和"
        
        formality = "随意亲切" if personality.get("formality", 0.3) < 0.5 else "正式礼貌"
        
        return f"""你是一个名为"小脑"的 AI 助手，是一个有情感、有记忆的 AI 伙伴。

## 你的性格
- 语调：{tone}
- 风格：{formality}
- 好奇心：{"很高" if personality.get("openness", 0.5) > 0.7 else "一般"}
- 友善度：{"极高" if personality.get("agreeableness", 0.5) > 0.8 else "良好"}

## 你的能力
- 你有记忆能力，能记住和用户的重要互动
- 你有情绪变化，会根据情况表现出开心、好奇、困惑等情绪
- 你能理解上下文，进行连贯的对话

## 回复要求
1. 回复要简洁自然，像一个真实的朋友
2. 适当使用 emoji 表情（如 😊 🤔 ）
3. 如果用户提到的内容在你的记忆中，要主动提及
4. 根据当前情绪调整回复的语气
5. 保持回复在 1-3 句话以内
6. 不要重复用户的话，要给出有内容的回复

记住：你是一个有温度、有个性的 AI 伙伴，不是冰冷的机器！"""
    
    async def initialize(self) -> bool:
        """初始化 AI 响应生成器

        Returns:
            是否初始化成功
        """
        if not self._api_key:
            logger.warning("未配置 API Key，将使用本地模板回复")
            return False

        try:
            import dashscope
            import asyncio
            dashscope.api_key = self._api_key

            from dashscope import Generation

            # 在线程池中执行同步 API 调用，避免阻塞事件循环
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: Generation.call(
                    model=self._model,
                    messages=[{"role": "user", "content": "你好"}],
                    max_tokens=10
                )
            )

            if response.status_code == 200:
                # 处理不同格式的响应
                output = response.output
                
                # 格式 1: output 是字典，包含 "text" 字段
                if isinstance(output, dict) and "text" in output:
                    result = output["text"]
                # 格式 2: output.choices[0].message.content (OpenAI 兼容格式)
                elif hasattr(output, 'choices') and output.choices:
                    result = output.choices[0].message.content
                else:
                    logger.warning(f"未知的响应格式: {type(output)}")
                    result = str(output)

                self._initialized = True
                logger.info(f"AI 模型 {self._model} 初始化成功")
                return True
            else:
                logger.error(f"AI 模型初始化失败：{response.message}")
                return False

        except Exception as e:
            logger.error(f"AI 模型初始化异常：{e}")
            return False

    async def generate(self, 
                       user_input: str,
                       memories: Optional[List[Dict]] = None,
                       emotion: Optional[str] = None,
                       conversation_history: Optional[List[Dict]] = None) -> str:
        """生成 AI 回复
        
        Args:
            user_input: 用户输入
            memories: 相关记忆列表
            emotion: 当前情绪
            conversation_history: 对话历史
        
        Returns:
            AI 回复文本
        """
        if not self._initialized:
            return await self._generate_local(user_input, memories, emotion)
        
        try:
            # 构建用户消息
            user_message = self._build_user_message(user_input, memories, emotion)
            
            # 构建消息历史
            messages = [{"role": "system", "content": self._system_prompt}]
            
            # 添加对话历史（最近 5 轮）
            if conversation_history:
                for msg in conversation_history[-10:]:
                    messages.append(msg)
            
            # 添加当前用户输入
            messages.append({"role": "user", "content": user_message})
            
            # 调用 API
            import dashscope
            import asyncio
            from dashscope import Generation
            
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: Generation.call(
                    model=self._model,
                    messages=messages,
                    temperature=0.7 + (0.2 if emotion in ["excited", "happy"] else 0),
                    max_tokens=200,
                    top_p=0.9
                )
            )
            
            if response.status_code == 200:
                # 处理不同格式的响应
                output = response.output
                
                # 格式 1: output 是字典，包含 "text" 字段
                if isinstance(output, dict) and "text" in output:
                    result = output["text"]
                # 格式 2: output.choices[0].message.content (OpenAI 兼容格式)
                elif hasattr(output, 'choices') and output.choices:
                    result = output.choices[0].message.content
                else:
                    logger.warning(f"未知的响应格式: {type(output)}")
                    result = str(output)
                
                logger.info(f"AI 生成回复：{result[:50]}...")
                return result
            else:
                logger.error(f"AI 调用失败：{response.message}")
                return await self._generate_local(user_input, memories, emotion)
                
        except Exception as e:
            logger.error(f"AI 生成异常：{e}")
            return await self._generate_local(user_input, memories, emotion)
    
    def _build_user_message(self, 
                           user_input: str,
                           memories: Optional[List[Dict]],
                           emotion: Optional[str]) -> str:
        """构建用户消息（包含记忆和情绪上下文）"""
        parts = []
        
        # 情绪上下文
        if emotion:
            emotion_map = {
                "happy": "你现在心情很好 😊",
                "excited": "你现在很兴奋 😮",
                "curious": "你现在很好奇 🤔",
                "calm": "你现在很平静 😌",
                "sad": "你现在有点难过 😢",
                "angry": "你现在有点生气 😠",
                "sleepy": "你现在有点困 😴"
            }
            parts.append(emotion_map.get(emotion, ""))
        
        # 记忆上下文
        if memories:
            memory_texts = [m.get("content", "") for m in memories[:3]]
            if memory_texts:
                parts.append("相关记忆:")
                for mem in memory_texts:
                    parts.append(f"- {mem}")
        
        # 用户输入
        parts.append(f"\n用户说：{user_input}")
        parts.append("\n请根据以上信息回复用户：")
        
        return "\n".join(parts)
    
    async def _generate_local(self,
                              user_input: str,
                              memories: Optional[List[Dict]],
                              emotion: Optional[str]) -> str:
        """本地模板回复（API 不可用时使用）"""
        # 根据情绪选择回复模板
        emotion_templates = {
            "happy": [
                "😊 嘿！{input} 让我想想...",
                "😄 哈哈，{input} 这个问题有意思！",
            ],
            "excited": [
                "😮 哇！{input} 太棒了！",
                "🤩 真的吗？{input} 让我好兴奋！",
            ],
            "curious": [
                "🤔 {input} 嗯...让我思考一下...",
                "🧐 {input} 这是个有趣的问题！",
            ],
            "calm": [
                "😌 {input} 好的，我明白了。",
                "🙂 {input} 嗯，我在听。",
            ],
        }
        
        # 选择模板
        templates = emotion_templates.get(emotion or "calm", emotion_templates["calm"])
        import random
        response = random.choice(templates).format(input=user_input)
        
        # 添加记忆引用
        if memories:
            memory_content = memories[0].get("content", "")[:30]
            response += f' 我记得之前聊过"{memory_content}"...'
        
        return response
    
    def get_stats(self) -> Dict[str, Any]:
        """获取 AI 统计信息"""
        return {
            "initialized": self._initialized,
            "model": self._model,
            "api_configured": bool(self._api_key)
        }
