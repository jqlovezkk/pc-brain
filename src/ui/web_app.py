"""PC Brain Web UI - FastAPI后端服务

提供Web管理界面和AI对话功能:
- 实时监控仪表盘
- AI对话界面
- 记忆管理
- 配置管理
- 日志查看
- WebSocket实时通信

使用方法:
    cd pc-brain
    python -m src.ui.web_app
    访问 http://localhost:8080
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, Optional, List
import asyncio
import json
import logging
import os
import sys
from datetime import datetime
from pathlib import Path

# 添加项目根目录到路径（支持多种运行方式）
CURRENT_DIR = Path(__file__).parent
PROJECT_ROOT = CURRENT_DIR.parent.parent  # src/ui -> src -> pc-brain

# 确保项目根目录在路径中
project_root_str = str(PROJECT_ROOT)
if project_root_str not in sys.path:
    sys.path.insert(0, project_root_str)

# 也添加src目录到路径
src_dir = str(PROJECT_ROOT / "src")
if src_dir not in sys.path:
    sys.path.insert(0, src_dir)

from core.brain import PCBrain
from core.event_bus import EventBus

# 配置日志：仅控制台输出（文件日志由 start.py 统一处理，避免重复写入）
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger("PCBrainWeb")

# ============ 生命周期管理 ============

# 跟踪 brain_instance 的来源：False = 由本模块创建，True = 由 start.py 注入
_is_injected = False


@asynccontextmanager
async def lifespan(app: FastAPI):
    """启动时初始化PC Brain"""
    global brain_instance, _is_injected

    logger.info("🌐 启动PC Brain Web服务...")

    # 检测是否已有大脑实例（由 start.py 注入，避免重复初始化）
    if brain_instance is None:
        # 独立启动模式：创建新实例
        logger.info("📦 独立模式：创建新的PC Brain实例...")
        config = load_config()
        brain_instance = PCBrain(config)
        await brain_instance.initialize()
        asyncio.create_task(brain_instance.start())
        _is_injected = False  # 本模块创建
    else:
        # 复用模式：实例已由 start.py 创建
        logger.info("♻️  复用模式：PC Brain实例已由启动脚本注入")
        _is_injected = True  # 外部注入

    logger.info("✅ PC Brain已启动")

    yield

    # 关闭时清理资源：仅当实例由本模块创建时才 shutdown
    # 外部注入的实例由 start.py 的 finally 块负责关闭
    if brain_instance is not None and not _is_injected:
        await brain_instance.shutdown()
        logger.info("👋 PC Brain已关闭")
    elif _is_injected:
        logger.info("👋 PC Brain由启动脚本负责关闭")


# 创建FastAPI应用
app = FastAPI(
    title="PC Brain Web UI",
    description="AI大脑管理界面和对话系统",
    version="1.0.0",
    lifespan=lifespan
)

# CORS配置：动态读取环境变量，支持端口变化
_cors_origins = os.environ.get("PCBRAIN_CORS_ORIGINS", "http://localhost:8080,http://127.0.0.1:8080")
allowed_origins = [o.strip() for o in _cors_origins.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 全局变量
brain_instance: Optional[PCBrain] = None
websocket_clients: List[WebSocket] = []


# ============ 数据模型 ============

class ChatMessage(BaseModel):
    """聊天消息模型"""
    role: str  # user / assistant
    content: str
    timestamp: Optional[str] = None


class ConfigUpdate(BaseModel):
    """配置更新模型"""
    section: str
    key: str
    value: Any


class MemoryAction(BaseModel):
    """记忆操作模型"""
    action: str  # delete / clear
    memory_id: Optional[str] = None


# ============ 生命周期管理（已在 lifespan 中处理） ============


def load_config() -> Dict[str, Any]:
    """从配置文件加载配置"""
    import yaml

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


# ============ 静态文件 ============

# 挂载静态文件目录（从项目根目录的 static/ 加载）
static_dir = PROJECT_ROOT / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
    logger.info(f"✅ 已挂载静态文件目录: {static_dir}")
else:
    logger.warning(f"⚠️ 静态文件目录不存在：{static_dir}")


# ============ API路由 ============

@app.get("/", response_class=HTMLResponse)
async def index():
    """返回主页面"""
    index_file = PROJECT_ROOT / "static" / "index.html"
    if index_file.exists():
        return index_file.read_text(encoding='utf-8')
    return HTMLResponse("<h1>PC Brain Web UI</h1><p>静态文件未找到</p>")


@app.get("/api/status")
async def get_status():
    """获取系统状态"""
    if not brain_instance:
        raise HTTPException(status_code=503, detail="PC Brain未初始化")
    
    status = brain_instance.get_status()
    return JSONResponse(status)


@app.get("/api/memory")
async def get_memory(k: int = 50):
    """获取记忆列表"""
    if not brain_instance:
        raise HTTPException(status_code=503, detail="PC Brain未初始化")
    
    memories = {
        "short_term": brain_instance.memory._short_term[:k],
        "mid_term": brain_instance.memory._mid_term[:k],
        "long_term": {},
        "stats": brain_instance.memory.get_stats()
    }
    
    # 展平长期记忆
    for category, items in brain_instance.memory._long_term.items():
        memories["long_term"][category] = items[:k]
    
    return JSONResponse(memories)


@app.post("/api/memory/action")
async def memory_action(action: MemoryAction):
    """记忆操作（删除/清空）"""
    if not brain_instance:
        raise HTTPException(status_code=503, detail="PC Brain未初始化")

    if action.action == "clear":
        brain_instance.memory.clear()
        return JSONResponse({"status": "ok", "message": "所有记忆已清空"})
    elif action.action == "delete" and action.memory_id:
        # 实现单条记忆删除
        memory_id = action.memory_id
        deleted = False
        
        # 尝试从短期记忆中删除
        for i, mem in enumerate(brain_instance.memory._short_term):
            if mem.get("id") == memory_id:
                brain_instance.memory._short_term.pop(i)
                deleted = True
                break
        
        # 如果没找到，尝试从中期记忆中删除
        if not deleted:
            for i, mem in enumerate(brain_instance.memory._mid_term):
                if mem.get("id") == memory_id:
                    brain_instance.memory._mid_term.pop(i)
                    deleted = True
                    break
        
        # 如果没找到，尝试从长期记忆中删除
        if not deleted:
            for category, items in brain_instance.memory._long_term.items():
                for i, mem in enumerate(items):
                    if mem.get("id") == memory_id:
                        brain_instance.memory._long_term[category].pop(i)
                        deleted = True
                        break
                if deleted:
                    break
        
        if deleted:
            # 保存更改到磁盘
            brain_instance.memory._save_to_disk()
            return JSONResponse({"status": "ok", "message": f"记忆 {memory_id} 已删除"})
        else:
            raise HTTPException(status_code=404, detail=f"记忆 {memory_id} 不存在")
    else:
        raise HTTPException(status_code=400, detail="无效的操作")


@app.get("/api/config")
async def get_config():
    """获取当前配置"""
    if not brain_instance:
        raise HTTPException(status_code=503, detail="PC Brain未初始化")

    # 读取配置文件
    config_file = PROJECT_ROOT / "config" / "soul_config.json"
    hardware_file = PROJECT_ROOT / "config" / "hardware.yaml"

    soul_config = {}
    if config_file.exists():
        with open(config_file, 'r', encoding='utf-8') as f:
            soul_config = json.load(f)

    hardware_config = {}
    if hardware_file.exists():
        import yaml
        with open(hardware_file, 'r', encoding='utf-8') as f:
            hardware_config = yaml.safe_load(f) or {}

    # 脱敏：隐藏 API Key
    brain_config = brain_instance.config.copy()
    if "ai" in brain_config and "api_key" in brain_config["ai"]:
        brain_config["ai"]["api_key"] = "***REDACTED***"

    return JSONResponse({
        "soul": soul_config,
        "hardware": hardware_config,
        "brain": brain_config
    })


@app.post("/api/config/update")
async def update_config(config_update: ConfigUpdate):
    """更新配置并持久化到文件"""
    if not brain_instance:
        raise HTTPException(status_code=503, detail="PC Brain未初始化")

    # 更新内存中的配置
    section = config_update.section
    key = config_update.key
    value = config_update.value

    if section not in brain_instance.config:
        brain_instance.config[section] = {}

    brain_instance.config[section][key] = value

    # 持久化到配置文件
    try:
        import yaml
        
        hardware_file = PROJECT_ROOT / "config" / "hardware.yaml"
        if hardware_file.exists():
            # 读取现有配置
            with open(hardware_file, 'r', encoding='utf-8') as f:
                current_config = yaml.safe_load(f) or {}
            
            # 更新配置
            if section not in current_config:
                current_config[section] = {}
            current_config[section][key] = value
            
            # 写回文件
            with open(hardware_file, 'w', encoding='utf-8') as f:
                yaml.dump(current_config, f, default_flow_style=False, allow_unicode=True)
            
            logger.info(f"✅ 配置已持久化: {section}.{key} = {value}")
        else:
            logger.warning(f"⚠️ 配置文件不存在: {hardware_file}")
    except Exception as e:
        logger.error(f"❌ 配置持久化失败: {e}")
        # 即使持久化失败，内存配置已更新，仍返回成功

    return JSONResponse({
        "status": "ok",
        "message": f"配置已更新并保存: {section}.{key}"
    })


@app.get("/api/logs")
async def get_logs(lines: int = 100):
    """获取日志"""
    log_file = PROJECT_ROOT / "data" / "pc_brain.log"

    if not log_file.exists():
        return JSONResponse({"logs": []})

    # 限制最大读取行数，防止内存溢出
    lines = min(lines, 2000)

    with open(log_file, 'r', encoding='utf-8') as f:
        all_lines = f.readlines()
        recent_lines = all_lines[-lines:]

    return JSONResponse({
        "logs": recent_lines,
        "total_lines": len(all_lines)
    })


@app.post("/api/chat")
async def chat(message: ChatMessage):
    """AI对话接口 - 调用真正的 AI API"""
    if not brain_instance:
        raise HTTPException(status_code=503, detail="PC Brain未初始化")

    user_text = message.content

    # 记录到记忆
    brain_instance.memory.store(user_text, {
        "category": "event",
        "type": "chat_message"
    })

    # 更新情绪
    await brain_instance.emotion.update("VOICE_DETECTED", intensity=0.5)

    # 检索相关记忆
    memories = brain_instance.memory.recall(user_text, k=3)

    # 获取当前情绪
    emotion = brain_instance.emotion.get_state()["emotion"]

    # 调用 AI 生成回复（优先使用 AI API）
    try:
        response_text = await brain_instance.ai.generate(
            user_input=user_text,
            memories=memories,
            emotion=emotion
        )
    except Exception as e:
        logger.error(f"AI 生成失败，使用降级模板: {e}")
        # 降级到本地模板
        memory_context = ""
        if memories:
            memory_context = "\n相关记忆:\n" + "\n".join([
                f"- {m['content']}" for m in memories
            ])

        responses = {
            "happy": f"😊 我很开心！关于'{user_text}'，{memory_context}",
            "excited": f"😮 太棒了！'{user_text}'！{memory_context}",
            "curious": f"🤔 让我想想...'{user_text}'，{memory_context}",
            "calm": f"😌 好的，'{user_text}'，{memory_context}",
        }
        response_text = responses.get(emotion, f"关于'{user_text}'，{memory_context}")

    # 存储响应到记忆
    brain_instance.memory.store(response_text, {
        "category": "event",
        "type": "ai_response"
    })

    return JSONResponse({
        "role": "assistant",
        "content": response_text,
        "emotion": emotion,
        "timestamp": datetime.now().isoformat()
    })


# ============ WebSocket实时通信 ============

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket端点 - 实时状态推送和对话"""
    await websocket.accept()
    websocket_clients.append(websocket)
    
    logger.info(f"🔌 WebSocket客户端已连接，当前连接数: {len(websocket_clients)}")
    
    try:
        while True:
            # 接收客户端消息
            data = await websocket.receive_text()
            
            try:
                message = json.loads(data)
                msg_type = message.get("type")
                
                if msg_type == "chat":
                    # AI对话
                    user_text = message.get("content", "")
                    response = await handle_chat_message(user_text)
                    await websocket.send_json(response)
                
                elif msg_type == "subscribe_status":
                    # 订阅状态更新
                    asyncio.create_task(push_status_loop(websocket))
                
                elif msg_type == "unsubscribe_status":
                    # 取消订阅
                    pass
                    
            except json.JSONDecodeError:
                await websocket.send_json({
                    "type": "error",
                    "message": "无效的JSON格式"
                })
    
    except WebSocketDisconnect:
        websocket_clients.remove(websocket)
        logger.info(f"🔌 WebSocket客户端断开，剩余连接数: {len(websocket_clients)}")
    except Exception as e:
        logger.error(f"WebSocket错误: {e}")
        if websocket in websocket_clients:
            websocket_clients.remove(websocket)


async def handle_chat_message(user_text: str) -> Dict[str, Any]:
    """处理聊天消息 - 调用真正的 AI API"""
    if not brain_instance:
        return {
            "type": "chat_response",
            "role": "assistant",
            "content": "系统未初始化",
            "emotion": "calm"
        }

    # 记录记忆
    brain_instance.memory.store(user_text, {
        "category": "event",
        "type": "chat_message"
    })

    # 更新情绪
    await brain_instance.emotion.update("VOICE_DETECTED", intensity=0.5)

    # 检索记忆
    memories = brain_instance.memory.recall(user_text, k=3)

    # 获取当前情绪
    emotion = brain_instance.emotion.get_state()["emotion"]

    # 调用 AI 生成回复（优先使用 AI API）
    try:
        response_text = await brain_instance.ai.generate(
            user_input=user_text,
            memories=memories,
            emotion=emotion
        )
    except Exception as e:
        logger.error(f"AI 生成失败，使用降级模板: {e}")
        # 降级到本地模板
        emotion_emojis = {
            "happy": "😊",
            "excited": "😮",
            "curious": "🤔",
            "calm": "😌",
            "sad": "😢",
            "angry": "😠",
            "sleepy": "😴"
        }
        emoji = emotion_emojis.get(emotion, "😌")
        
        memory_context = ""
        if memories:
            memory_context = "\n\n💭 相关记忆:\n" + "\n".join([
                f"• {m['content']}" for m in memories
            ])
        
        responses = {
            "happy": f"{emoji} 我很开心！关于'{user_text}'，我记得一些相关内容。{memory_context}",
            "excited": f"{emoji} 太棒了！'{user_text}'，这让我想起了一些事情！{memory_context}",
            "curious": f"{emoji} 让我想想...'{user_text}'，我有些相关的记忆。{memory_context}",
            "calm": f"{emoji} 好的，'{user_text}'，我明白了。{memory_context}",
        }
        response_text = responses.get(emotion, f"{emoji} 关于'{user_text}'，{memory_context}")

    # 存储响应到记忆
    brain_instance.memory.store(response_text, {
        "category": "event",
        "type": "ai_response"
    })

    return {
        "type": "chat_response",
        "role": "assistant",
        "content": response_text,
        "emotion": emotion,
        "timestamp": datetime.now().isoformat(),
        "memory_count": brain_instance.memory.size()
    }


async def push_status_loop(websocket: WebSocket, interval: float = 2.0):
    """循环推送状态到WebSocket（带断连检测）"""
    push_count = 0
    max_failures = 3
    consecutive_failures = 0

    try:
        while consecutive_failures < max_failures:
            try:
                if brain_instance:
                    status = brain_instance.get_status()
                    await websocket.send_json({
                        "type": "status_update",
                        "data": status,
                        "timestamp": datetime.now().isoformat()
                    })
                    consecutive_failures = 0  # 重置失败计数
                    push_count += 1

                await asyncio.sleep(interval)

            except RuntimeError:
                # WebSocket 已关闭
                logger.debug("Status push: WebSocket已关闭")
                break
            except Exception as e:
                consecutive_failures += 1
                if consecutive_failures >= max_failures:
                    logger.warning(f"Status push: 连续{max_failures}次失败，退出推送循环")
                    raise
                logger.debug(f"Status push 失败 ({consecutive_failures}/{max_failures}): {e}")
                await asyncio.sleep(1)  # 短暂等待

    except asyncio.CancelledError:
        logger.debug(f"Status push loop 取消 (已推送 {push_count} 次)")
        raise
    except Exception as e:
        logger.debug(f"Status push loop 结束: {e}")


# ============ 广播函数 ============

async def broadcast_to_websockets(message: Dict[str, Any]):
    """广播消息到所有WebSocket客户端"""
    disconnected = []
    for client in websocket_clients:
        try:
            await client.send_json(message)
        except:
            disconnected.append(client)
    
    # 清理断开的连接
    for client in disconnected:
        if client in websocket_clients:
            websocket_clients.remove(client)


# ============ 主程序入口 ============

if __name__ == "__main__":
    import uvicorn

    print("=" * 60)
    print("🧠 PC Brain Web UI 启动中...")
    print("=" * 60)
    print("\n📱 访问地址: http://localhost:8080")
    print("🔌 API文档: http://localhost:8080/docs")
    print("\n按 Ctrl+C 停止服务\n")

    uvicorn.run(
        "src.ui.web_app:app",
        host="0.0.0.0",
        port=8080,
        reload=False,
        log_level="info"
    )
