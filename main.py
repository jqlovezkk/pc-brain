# PC Brain 主程序入口
"""
PC Brain - AI大脑系统

使用方法:
    python main.py
"""

import sys
import os
import asyncio
import logging

# 添加src目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from core.brain import PCBrain


def setup_logging():
    """配置日志系统"""
    # 确保data目录存在
    os.makedirs("data", exist_ok=True)
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('data/pc_brain.log', encoding='utf-8')
        ]
    )


async def main():
    """主函数"""
    # 配置日志
    setup_logging()
    
    logger = logging.getLogger("PCBrain")
    logger.info("=" * 60)
    logger.info("PC Brain - AI大脑系统")
    logger.info("=" * 60)
    
    # 加载保密配置
    secrets_path = "config/secrets.yaml"
    api_key = ""
    if os.path.exists(secrets_path):
        import yaml
        with open(secrets_path, 'r', encoding='utf-8') as f:
            secrets = yaml.safe_load(f)
            api_key = secrets.get("dashscope_api_key", "")
    
    # 环境变量优先
    if not api_key:
        api_key = os.getenv("DASHSCOPE_API_KEY", "")

    # 配置
    config = {
        "memory": {
            "max_short_term": 10,
            "max_mid_term": 100,
            "data_dir": "data"
        },
        "emotion": {
            "decay_rate": 0.01
        },
        "ai": {
            # 通义千问 API Key（从配置文件加载）
            "api_key": api_key,
            "model": "qwen-turbo",
            "personality": {
                "extraversion": 0.7,
                "formality": 0.3,
                "openness": 0.8,
                "agreeableness": 0.9
            }
        },
        "tts": {
            "primary": "edge_tts",  # 或 "kokoro"
            "voice": "zh-CN-XiaoxiaoNeural",
            "rate": "+10%"
        }
    }
    
    # 创建并启动大脑
    brain = PCBrain(config)
    
    try:
        await brain.start()
    except KeyboardInterrupt:
        logger.info("收到中断信号，正在关闭...")
        await brain.shutdown()
    except Exception as e:
        logger.error(f"运行错误: {e}")
        await brain.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
