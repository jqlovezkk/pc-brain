"""情绪引擎测试"""
import pytest
import asyncio
from cognition.emotion_engine import EmotionEngine


class TestEmotionEngine:
    """情绪引擎测试类"""
    
    def test_initialization(self, emotion_engine):
        """测试初始化"""
        assert emotion_engine is not None
        state = emotion_engine.get_state()
        assert state["valence"] == 0.5
        assert state["arousal"] == 0.5
        # 0.5 valence + 0.5 arousal = happy (根据情感环)
        assert state["emotion"] == "happy"
    
    @pytest.mark.asyncio
    async def test_update_emotion_positive(self, emotion_engine):
        """测试积极事件更新情绪"""
        result = await emotion_engine.update("FACE_FOUND", intensity=1.0)
        
        assert result["valence"] > 0.5
        assert result["arousal"] > 0.5
        assert result["emotion"] in ["happy", "excited"]
    
    @pytest.mark.asyncio
    async def test_update_emotion_negative(self, emotion_engine):
        """测试消极事件更新情绪"""
        result = await emotion_engine.update("LONG_SILENCE", intensity=1.0)
        
        assert result["valence"] < 0.5
        assert result["arousal"] < 0.5
    
    @pytest.mark.asyncio
    async def test_update_emotion_intensity(self, emotion_engine):
        """测试事件强度影响"""
        result_weak = await emotion_engine.update("FACE_FOUND", intensity=0.2)
        
        # 重置
        emotion_engine.reset()
        
        result_strong = await emotion_engine.update("FACE_FOUND", intensity=1.0)
        
        # 高强度应该有更大的变化
        assert result_strong["valence"] > result_weak["valence"]
    
    @pytest.mark.asyncio
    async def test_update_unknown_event(self, emotion_engine):
        """测试未知事件"""
        result = await emotion_engine.update("UNKNOWN_EVENT", intensity=1.0)
        
        # 应该有默认处理
        assert "valence" in result
        assert "arousal" in result
    
    def test_decay(self, emotion_engine):
        """测试情绪衰减"""
        # 先设置为积极状态
        emotion_engine._valence = 0.8
        emotion_engine._arousal = 0.8
        
        # 衰减
        result = emotion_engine.decay(rate=0.1)
        
        # 应该向中性靠近
        assert result["valence"] < 0.8
        assert abs(result["arousal"] - 0.5) < 0.3
    
    def test_get_emotion_color(self, emotion_engine):
        """测试情绪颜色"""
        emotion_engine._valence = 0.8
        emotion_engine._arousal = 0.8
        assert emotion_engine.get_emotion_color() == "#FF00FF"  # excited=紫色
        
        emotion_engine._valence = 0.8
        emotion_engine._arousal = 0.5
        assert emotion_engine.get_emotion_color() == "#FFD700"  # happy=金色
    
    def test_valence_arousal_to_emotion(self):
        """测试情绪映射"""
        # 高唤醒+积极
        emotion = EmotionEngine._valence_arousal_to_emotion(0.8, 0.9)
        assert emotion == "excited"
        
        # 低唤醒+积极
        emotion = EmotionEngine._valence_arousal_to_emotion(0.8, 0.2)
        assert emotion == "calm"
        
        # 高唤醒+消极
        emotion = EmotionEngine._valence_arousal_to_emotion(-0.8, 0.9)
        assert emotion == "angry"
        
        # 中性
        emotion = EmotionEngine._valence_arousal_to_emotion(0.0, 0.5)
        assert emotion == "curious"
    
    def test_reset(self, emotion_engine):
        """测试重置"""
        emotion_engine._valence = 0.9
        emotion_engine._arousal = 0.9
        
        emotion_engine.reset()
        
        assert emotion_engine._valence == 0.5
        assert emotion_engine._arousal == 0.5
    
    def test_get_stats(self, emotion_engine):
        """测试统计信息"""
        emotion_engine._valence = 0.7
        emotion_engine._arousal = 0.6
        
        stats = emotion_engine.get_stats()
        
        assert "current_emotion" in stats
        assert "valence" in stats
        assert "arousal" in stats
        assert "emotion_color" in stats
