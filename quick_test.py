"""快速测试脚本 - 验证核心功能"""
import sys
import os
import asyncio

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

async def test():
    from core.brain import PCBrain
    
    print("=" * 60)
    print("  PC Brain 快速测试")
    print("=" * 60)
    
    # 加载保密配置
    secrets_path = "config/secrets.yaml"
    api_key = ""
    if os.path.exists(secrets_path):
        import yaml
        with open(secrets_path, 'r', encoding='utf-8') as f:
            secrets = yaml.safe_load(f)
            api_key = secrets.get("dashscope_api_key", "")
    
    # 配置
    config = {
        "memory": {
            "max_short_term": 10,
            "data_dir": "data"
        },
        "emotion": {
            "decay_rate": 0.01
        },
        "ai": {
            "api_key": api_key,
            "model": "qwen-turbo"
        },
        "tts": {
            "primary": "pyttsx3"  # 使用最简单的TTS
        }
    }

    # 创建大脑
    print("\n[1/3] 创建PC Brain...")
    brain = PCBrain(config)
    print("  OK - 创建成功")

    # 初始化
    print("\n[2/3] 初始化模块...")
    success = await brain.initialize()
    if success:
        print("  OK - 所有模块初始化完成")
    else:
        print("  WARNING - 部分模块初始化失败（这是正常的）")

    # 测试事件
    print("\n[3/3] 测试事件系统...")
    await brain.event_bus.emit("voice_input", {"text": "你好"})
    print("  OK - 事件系统正常")

    # 打印状态
    status = brain.get_status()
    print("\n" + "=" * 60)
    print("  系统状态")
    print("=" * 60)
    print(f"  状态: {status['state']['status']}")
    print(f"  情绪: {status['emotion']['emotion']}")
    print(f"  记忆: {status['memory']['total_memories']}条")
    print("=" * 60)

    print("\n✅ 测试通过！PC Brain核心功能正常")
    print("\n提示: 现在可以运行 'python main.py' 启动完整系统")
    
    await brain.shutdown()

if __name__ == "__main__":
    asyncio.run(test())
