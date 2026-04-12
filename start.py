"""PC Brain 统一启动脚本

同时启动核心AI系统和Web管理界面

使用方法:
    python start.py              # 同时启动核心+Web UI
    python start.py --core-only  # 仅启动核心系统
    python start.py --web-only   # 仅启动Web UI
    python start.py --both       # 同时启动（默认）
"""

import argparse
import asyncio
import logging
import os
import socket
import sys
from pathlib import Path

# 添加项目根目录到路径
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "src"))

# 创建日志目录
LOG_DIR = PROJECT_ROOT / "data"
LOG_DIR.mkdir(exist_ok=True)
LOG_FILE = LOG_DIR / "pc_brain.log"

# 配置日志：同时输出到控制台和文件（统一配置，不重复）
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(LOG_FILE, encoding='utf-8', mode='a')
    ]
)
logger = logging.getLogger("Launcher")


def check_port_available(port: int) -> bool:
    """检测端口是否可用"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.bind(("0.0.0.0", port))
        return True
    except OSError:
        return False
    finally:
        sock.close()


def load_config() -> dict:
    """从配置文件加载配置（统一入口，web_app 可复用）"""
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


async def start_core_system(speak_welcome: bool = True):
    """启动核心AI系统
    
    Args:
        speak_welcome: 是否播放欢迎语（避免重复）
    """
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

    # 欢迎语（仅核心模式播放）
    if speak_welcome:
        await brain.event_bus.emit("speak", {
            "text": "你好！我是小脑，你的AI助手。很高兴为你服务！",
            "emotion": "happy"
        })

    logger.info("✅ PC Brain核心系统已启动")
    return brain


async def start_web_ui(brain_instance=None, preferred_port=8080):
    """启动Web UI

    Args:
        brain_instance: 已初始化的PCBrain实例（可选，避免重复初始化）
        preferred_port: 首选端口

    Returns:
        uvicorn.Server 实例
    """
    import uvicorn

    logger.info("🌐 启动Web UI服务...")

    # 端口检测：如果占用则自动选择备用端口（启动前检测，避免浪费资源）
    port = preferred_port
    max_retries = 5
    for attempt in range(max_retries):
        if check_port_available(port):
            break  # 端口可用
        port += 1
        if attempt == 0:
            logger.warning(f"⚠️ 端口 {preferred_port} 已被占用，尝试备用端口...")
    else:
        logger.error(f"❌ 端口 {preferred_port}-{port} 均被占用，无法启动Web UI")
        return None

    if port != preferred_port:
        logger.info(f"🔌 使用备用端口: {port}")

    # 如果已有大脑实例，注入到 web_app 模块，避免重复初始化
    if brain_instance:
        import src.ui.web_app as web_app_module
        web_app_module.brain_instance = brain_instance
        logger.info("♻️  复用已启动的PC Brain实例")

    # 通过环境变量传递端口和 CORS 原点，让 web_app 动态配置
    os.environ.setdefault("PCBRAIN_WEB_PORT", str(port))
    os.environ.setdefault("PCBRAIN_CORS_ORIGINS", f"http://localhost:{port},http://127.0.0.1:{port}")

    # 配置uvicorn
    config = uvicorn.Config(
        "src.ui.web_app:app",
        host="0.0.0.0",
        port=port,
        log_level="info",
        access_log=False
    )

    server = uvicorn.Server(config)

    # 在后台启动
    asyncio.create_task(server.serve())

    logger.info(f"✅ Web UI服务已启动，访问: http://localhost:{port}")
    return server




async def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="PC Brain 启动脚本")
    parser.add_argument(
        "--mode",
        choices=["core-only", "web-only", "both"],
        default="both",
        help="启动模式: core-only (仅核心), web-only (仅Web), both (两者)"
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8080,
        help="Web UI端口（默认 8080）"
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
    web_port = None
    core_speaks_welcome = args.mode == "core-only"  # 仅 core-only 模式播放欢迎语

    try:
        # 启动核心系统（both 模式不播放欢迎语，由 Web UI 生命周期处理）
        if args.mode in ["core-only", "both"]:
            core = await start_core_system(speak_welcome=core_speaks_welcome)

        # 启动Web UI（传入大脑实例，避免重复初始化）
        if args.mode in ["web-only", "both"]:
            web = await start_web_ui(brain_instance=core, preferred_port=args.port)
            if web:
                web_port = web.config.port

        print()
        print("=" * 60)
        print("✅ PC Brain 已就绪")
        print("=" * 60)
        print()

        if args.mode in ["web-only", "both"] and web_port:
            print(f"📱 Web UI: http://localhost:{web_port}")
            print(f"🔌 API文档: http://localhost:{web_port}/docs")
            print()
        elif args.mode in ["web-only", "both"] and not web_port:
            print("⚠️  Web UI启动失败")
            print()

        print("按 Ctrl+C 停止服务")
        print()

        # 保持运行
        while True:
            await asyncio.sleep(1)

    except KeyboardInterrupt:
        logger.info("\n👋 收到停止信号...")
    finally:
        # 清理资源（防止重复 shutdown）
        if core:
            try:
                await core.shutdown()
            except Exception as e:
                logger.debug(f"Core shutdown already handled: {e}")
        logger.info("✅ 所有服务已关闭")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 再见!")
