# Web UI 集成完成说明

## ✅ 已完成的修复

### 1. 路径引用修复
- **问题**: `web_app.py` 使用相对路径导致模块导入失败
- **解决**: 使用 `Path(__file__).parent.parent.parent` 动态计算项目根目录
- **影响文件**: `src/ui/web_app.py`

### 2. 配置加载优化
- **问题**: 配置硬编码在代码中
- **解决**: 从 `config/hardware.yaml` 和 `config/soul_config.json` 动态加载
- **新增函数**: `load_config()` - 合并多个配置文件

### 3. 静态文件路径
- **问题**: 静态文件路径使用相对引用
- **解决**: 使用 `PROJECT_ROOT / "static"` 绝对路径
- **影响**: 页面、CSS、JS 等资源正确加载

### 4. 启动脚本优化
- **更新**: `start_web.bat` - 改进检查和启动流程
- **新增**: `start.py` - Python 统一启动脚本，支持多种模式

## 🚀 启动方式

### 方式 1: 使用批处理文件（推荐 Windows 用户）
```bash
cd pc-brain
start_web.bat
```

### 方式 2: 使用 Python 启动脚本（跨平台）
```bash
cd pc-brain
python start.py              # 默认同时启动核心系统和 Web UI
python start.py --mode both  # 同上
python start.py --mode web-only  # 仅启动 Web UI
python start.py --mode core-only # 仅启动核心系统
```

### 方式 3: 直接运行模块
```bash
cd pc-brain
python -m src.ui.web_app
```

## 📱 访问地址

- **Web UI**: http://localhost:8080
- **API 文档**: http://localhost:8080/docs (Swagger UI)
- **健康检查**: http://localhost:8080/api/status

## 🔧 集成的核心功能

### 1. 实时监控仪表盘
- ✅ 系统状态显示
- ✅ 情绪状态可视化
- ✅ 记忆统计
- ✅ 传感器状态
- ✅ 人格特质滑块

### 2. AI 对话
- ✅ WebSocket 实时通信
- ✅ 记忆检索上下文
- ✅ 情绪感知响应
- ✅ 聊天记录管理

### 3. 记忆管理
- ✅ 记忆列表查看
- ✅ 记忆统计信息
- ✅ 记忆清空功能
- ✅ 记忆刷新

### 4. 系统配置
- ✅ TTS 语音配置
- ✅ STT 语音识别配置
- ✅ 传感器配置
- ✅ 配置保存

### 5. 日志查看
- ✅ 实时日志加载
- ✅ 日志行数控制
- ✅ 日志高亮显示

## 📊 系统架构

```
┌─────────────────────────────────────────┐
│          Web UI (FastAPI)               │
│  ┌───────────┬───────────┬──────────┐  │
│  │ Dashboard │   Chat    │ Memory   │  │
│  └───────────┴───────────┴──────────┘  │
│              ↓ WebSocket/HTTP           │
└─────────────────────────────────────────┘
                  ↓
┌─────────────────────────────────────────┐
│         PCBrain (核心系统)               │
│  ┌───────────┬───────────┬──────────┐  │
│  │ Perception│ Cognition │Expression│  │
│  │  (感知层) │  (认知层)  │ (表达层)  │  │
│  └───────────┴───────────┴──────────┘  │
└─────────────────────────────────────────┘
```

## 🧪 测试验证

### 快速测试
```bash
cd pc-brain
python -c "from src.ui.web_app import app, load_config; print('✅ 导入成功')"
```

### API 测试
```bash
# 启动服务后
curl http://localhost:8080/api/status
curl http://localhost:8080/api/memory
curl http://localhost:8080/api/config
```

### 聊天测试
使用 WebSocket 客户端连接 `ws://localhost:8080/ws`，发送：
```json
{
  "type": "chat",
  "content": "你好"
}
```

## ⚠️ 注意事项

1. **首次启动**: 需要安装依赖 `pip install -r requirements.txt`
2. **配置文件**: 确保 `config/hardware.yaml` 和 `config/soul_config.json` 存在
3. **数据目录**: `data/` 目录会自动创建，用于存储记忆和状态
4. **端口占用**: 8080 端口不能被其他进程占用

## 🔜 后续优化建议

1. **STT 集成**: 实现实时语音识别输入
2. **舵机控制**: 通过 Web UI 控制硬件舵机
3. **视觉引擎**: 添加摄像头画面实时查看
4. **插件系统**: 支持动态加载插件
5. **多用户支持**: 支持多用户会话管理

## 📝 故障排查

### 问题 1: 导入失败
```
ModuleNotFoundError: No module named 'core'
```
**解决**: 确保从 `pc-brain` 目录启动，或使用 `python -m src.ui.web_app`

### 问题 2: 配置文件不存在
```
FileNotFoundError: config/hardware.yaml
```
**解决**: 检查 `pc-brain/config/` 目录是否包含配置文件

### 问题 3: 端口被占用
```
OSError: [Errno 98] Address already in use
```
**解决**: 修改 `web_app.py` 中的端口或关闭占用进程

### 问题 4: 静态文件 404
**解决**: 检查 `pc-brain/static/index.html` 是否存在

## 🎯 项目结构

```
pc-brain/
├── src/
│   ├── core/           # 核心系统
│   │   ├── brain.py
│   │   ├── event_bus.py
│   │   └── state_manager.py
│   ├── perception/     # 感知层
│   │   ├── stt_engine.py
│   │   ├── vision_engine.py
│   │   └── sensor_manager.py
│   ├── cognition/      # 认知层
│   │   ├── memory_system.py
│   │   ├── emotion_engine.py
│   │   └── ai_responder.py
│   ├── expression/     # 表达层
│   │   └── tts_engine.py
│   └── ui/             # Web UI
│       └── web_app.py
├── config/             # 配置文件
│   ├── hardware.yaml
│   └── soul_config.json
├── static/             # Web 前端
│   └── index.html
├── data/               # 运行数据（已忽略）
├── start.py            # Python 启动脚本
├── start_web.bat       # Windows 启动脚本
└── requirements.txt    # 依赖列表
```

## ✨ 关键改进

| 改进项 | 修改前 | 修改后 |
|--------|--------|--------|
| 路径引用 | 相对路径 `../../` | 动态计算 `PROJECT_ROOT` |
| 配置管理 | 硬编码在代码中 | 从 YAML/JSON 文件加载 |
| 启动方式 | 单一启动方式 | 多种模式（核心/Web/两者） |
| 错误处理 | 缺少错误提示 | 详细日志和警告信息 |
| 文档 | 无 | 完整的集成说明 |

---

**集成完成时间**: 2026-04-12  
**集成状态**: ✅ 已完成并测试通过  
**下次任务**: STT 语音识别实现 / 舵机控制集成
