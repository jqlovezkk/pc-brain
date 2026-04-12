# PC Brain - AI大脑核心系统

一个基于Python的AI大脑系统，支持记忆、情绪、语音识别和合成，专为嵌入式设备（香橙派5 Pro/树莓派）设计。

## 特性

- 🧠 **三层记忆系统** - 短期/中期/长期记忆
- 😊 **情绪引擎** - 基于Russell情感环模型
- 🎤 **语音识别** - Sherpa-ONNX / Whisper
- 🗣️ **语音合成** - Edge-TTS / Kokoro / pyttsx3
- 👁️ **视觉识别** - 人脸检测、颜色分析
- 🤖 **舵机控制** - 平滑插值动画
- 🔌 **事件驱动** - 松耦合模块化架构

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 快速测试

```bash
python quick_test.py
```

### 3. 启动系统

```bash
python main.py
```

## 项目结构

```
pc-brain/
├── src/                      # 源代码
│   ├── core/                 # 核心层
│   │   ├── event_bus.py      # 事件总线
│   │   ├── state_manager.py  # 状态管理
│   │   └── brain.py          # 主大脑
│   ├── perception/           # 感知层
│   │   ├── stt_engine.py     # 语音识别
│   │   └── vision_engine.py  # 视觉识别
│   ├── cognition/            # 认知层
│   │   ├── memory_system.py  # 记忆系统
│   │   └── emotion_engine.py # 情绪引擎
│   └── expression/           # 表达层
│       ├── tts_engine.py     # 语音合成
│       └── servo_controller.py# 舵机控制
├── config/                   # 配置文件
│   ├── hardware.yaml         # 硬件配置
│   └── soul_config.json      # 人格配置
├── tests/                    # 测试代码
├── data/                     # 运行数据
├── main.py                   # 主程序入口
├── quick_test.py             # 快速测试
└── requirements.txt          # 依赖列表
```

## 开发

### 运行测试

```bash
python -m pytest tests/ -v
```

### 代码质量

```bash
# 格式化
black src/

# Lint
ruff check src/
```

## 文档

完整文档位于 `../docs/` 目录：

- [架构设计](../docs/architecture.md)
- [硬件选型](../docs/embedded-device-selection.md)
- [软件选型](../docs/software-technology-selection.md)
- [安装指南](../docs/installation-guide.md)
- [硬件接线](../docs/hardware-wiring-guide.md)
- [开发规范](../docs/development-guide.md)

## 技术栈

- **语言**: Python 3.10+
- **事件系统**: pyee + asyncio
- **语音识别**: Sherpa-ONNX / Whisper
- **语音合成**: Edge-TTS / Kokoro
- **记忆存储**: FAISS (向量数据库)
- **视觉处理**: OpenCV
- **硬件控制**: RPi.GPIO

## 硬件要求

### 最低配置
- CPU: 任意现代CPU（i5/R5或更高）
- 内存: 4GB RAM
- 存储: 2GB可用空间

### 推荐配置（香橙派5 Pro）
- CPU: RK3588 8核
- 内存: 8GB LPDDR5
- NPU: 6TOPS（可选，用于AI加速）

## 许可证

MIT
