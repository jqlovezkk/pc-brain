# AI 模型配置指南

## 配置 API Key

PC Brain 支持通义千问 (Qwen) 大语言模型，需要配置 API Key。

### 方法 1: 环境变量（推荐）

```bash
# Windows PowerShell
$env:DASHSCOPE_API_KEY="your-api-key-here"

# Windows CMD
set DASHSCOPE_API_KEY=your-api-key-here

# Linux/macOS
export DASHSCOPE_API_KEY="your-api-key-here"
```

### 方法 2: 修改 main.py

编辑 `main.py` 中的配置：

```python
config = {
    "ai": {
        "api_key": "sk-your-api-key-here",  # 替换为你的密钥
        "model": "qwen-turbo",
        ...
    }
}
```

## 获取 API Key

1. 访问 [通义千问控制台](https://dashscope.console.aliyun.com/)
2. 注册/登录账号
3. 创建 API Key
4. 复制 Key 到配置中

## 可用模型

| 模型 | 说明 | 推荐场景 |
|------|------|---------|
| `qwen-turbo` | 快速响应，成本低 | 日常对话 |
| `qwen-plus` | 平衡性能和成本 | 复杂任务 |
| `qwen-max` | 最强性能 | 专业场景 |

## 验证配置

运行快速测试验证：

```bash
python quick_test.py
```

如果看到 "✅ AI 模型就绪" 说明配置成功！

## 降级方案

如果没有配置 API Key，系统会自动使用本地模板回复，虽然不够智能但仍可使用。
