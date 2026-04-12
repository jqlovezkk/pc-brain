"""PC Brain 统一启动脚本

同时启动核心AI系统和Web管理界面

使用方法:
    python start.py              # 仅启动Web UI
    python start.py --core-only  # 仅启动核心系统
    python start.py --web-only   # 仅启动Web UI
    python start.py --both       # 同时启动（默认）
"""

import asyncio
import sys
import os
from pathlib import Path

# 添加项目根目录到路径
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "src"))

import argparse
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)-8s | %(name)s | %(message)s'
)
logger = logging.getLogger("Launcher")


async def start_core_system():
    """启动核心AI系统"""
    from core.brain import PCBrain
    
    logger.info("🧠 启动PC Brain核心系统...")
    
    # 加载配置
    config = load_config()
    
    # 创建大脑实例
    brain = PCBrain(config)
    
    # 初始化
    success = await brain.initialize()
    if not success:
        logger.error("❌ 核心系统初始化失败")
        return None
    
    # 启动主循环
    asyncio.create_task(brain.start())
    
    logger.info("✅ PC Brain核心系统已启动")
    return brain


async def start_web_ui():
    """启动Web UI"""
    import uvicorn
    
    logger.info("🌐 启动Web UI服务...")
    
    # 配置uvicorn
    config = uvicorn.Config(
        "src.ui.web_app:app",
        host="0.0.0.0",
        port=8080,
        log_level="info",
        access_log=False
    )
    
    server = uvicorn.Server(config)
    
    # 在后台启动
    asyncio.create_task(server.serve())
    
    logger.info("✅ Web UI服务已启动，访问: http://localhost:8080")
    return server


def load_config():
    """从配置文件加载配置"""
    import yaml
    import json
    
    config = {}
    
    # 加载硬件配置
    hardware_file = PROJECT_ROOT / "config" / "hardware.yaml"
    if hardware_file.exists():
        with open(hardware_file, 'r', encoding='utf-8') as f:
            hardware_config = yaml.safe_load(f)
            config.update(hardware_config)
        logger.info(f"✅ 已加载硬件配置: {hardware_file}")
    
    # 加载人格配置
    soul_file = PROJECT_ROOT / "config" / "soul_config.json"
    if soul_file.exists():
        with open(soul_file, 'r', encoding='utf-8') as f:
            soul_config = json.load(f)
            config["soul"] = soul_config
        logger.info(f"✅ 已加载人格配置: {soul_file}")
    
    # 设置默认配置
    config.setdefault("memory", {
        "max_short_term": 10,
        "max_mid_term": 100,
        "data_dir": str(PROJECT_ROOT / "data")
    })
    config.setdefault("emotion", {
        "decay_rate": 0.01
    })
    config.setdefault("tts", {
        "primary": "edge_tts",
        "voice": "zh-CN-XiaoxiaoNeural",
        "rate": "+10%"
    })
    config.setdefault("stt", {
        "primary": "sherpa_onnx"
    })
    config.setdefault("vision", {
        "camera_index": 0
    })
    
    # sensors 配置可能已来自 hardware.yaml（列表格式）
    if "sensors" not in config:
        config["sensors"] = []
    
    return config


async def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="PC Brain 启动脚本")
    parser.add_argument(
        "--mode",
        choices=["core-only", "web-only", "both"],
        default="both",
        help="启动模式: core-only (仅核心), web-only (仅Web), both (两者)"
    )
    args = parser.parse_args()
    
    print("=" * 60)
    print("🧠 PC Brain - AI大脑系统")
    print("=" * 60)
    print()
    
    # 创建必要目录
    for dir_name in ["data", "photos", "models", "static"]:
        (PROJECT_ROOT / dir_name).mkdir(exist_ok=True)
    
    core = None
    web = None
    
    try:
        # 启动核心系统
        if args.mode in ["core-only", "both"]:
            core = await start_core_system()
        
        # 启动Web UI
        if args.mode in ["web-only", "both"]:
            web = await start_web_ui()
        
        print()
        print("=" * 60)
        print("✅ PC Brain 已就绪")
        print("=" * 60)
        print()
        
        if args.mode in ["web-only", "both"]:
            print("📱 Web UI: http://localhost:8080")
            print("🔌 API文档: http://localhost:8080/docs")
            print()
        
        print("按 Ctrl+C 停止服务")
        print()
        
        # 保持运行
        while True:
            await asyncio.sleep(1)
            
    except KeyboardInterrupt:
        logger.info("\n👋 收到停止信号...")
    finally:
        # 清理资源
        if core:
            await core.shutdown()
        logger.info("✅ 所有服务已关闭")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 再见!")
