"""测试通义千问 API 连接

使用方法:
    python test_ai_api.py
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "src"))

import asyncio
import yaml


async def test_ai_api():
    """测试 AI API 连接"""
    print("=" * 60)
    print("🧪 通义千问 API 连接测试")
    print("=" * 60)
    print()

    # 加载配置
    config_file = PROJECT_ROOT / "config" / "hardware.yaml"
    if not config_file.exists():
        print("❌ 配置文件不存在: config/hardware.yaml")
        return

    with open(config_file, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)

    ai_config = config.get("ai", {})
    api_key = ai_config.get("api_key")
    model = ai_config.get("model", "qwen-plus")

    print(f"📋 配置信息:")
    print(f"   API Key: {api_key[:10]}...{api_key[-5:] if api_key else '未配置'}")
    print(f"   模型: {model}")
    print()

    if not api_key:
        print("❌ API Key 未配置")
        print("   请在 config/hardware.yaml 中配置 ai.api_key")
        return

    # 测试 API
    print("🔌 正在连接通义千问 API...")
    try:
        import dashscope
        from dashscope import Generation
        
        dashscope.api_key = api_key

        # 测试请求
        print("📤 发送测试请求...")
        response = Generation.call(
            model=model,
            messages=[{"role": "user", "content": "你好"}],
            max_tokens=50
        )

        print()
        print(f"📥 完整响应:")
        print(f"   status_code: {response.status_code}")
        print(f"   code: {getattr(response, 'code', 'N/A')}")
        print(f"   message: {getattr(response, 'message', 'N/A')}")
        print(f"   output: {getattr(response, 'output', 'N/A')}")
        print(f"   request_id: {getattr(response, 'request_id', 'N/A')}")
        print()

        if response.status_code == 200 and response.output:
            output = response.output
            
            # 处理不同格式
            if isinstance(output, dict) and "text" in output:
                result = output["text"]
            elif hasattr(output, 'choices') and output.choices:
                result = output.choices[0].message.content
            else:
                result = str(output)
            
            print("✅ API 连接成功！")
            print(f"   测试回复: {result}")
            print()
            print("=" * 60)
            print("🎉 AI API 配置正确，可以正常使用了！")
            print("=" * 60)
        else:
            print(f"❌ API 调用失败")
            print(f"   状态码: {response.status_code}")
            print(f"   错误信息: {response.message}")
            print()
            print("🔍 可能的原因:")
            print("   1. API Key 无效或已过期")
            print("   2. 模型名称不正确")
            print("   3. 网络连接问题")
            print("   4. API 服务不可用")
            print()
            print("💡 解决方法:")
            print("   1. 检查 API Key 是否正确")
            print("   2. 尝试使用其他模型 (qwen-turbo, qwen-plus)")
            print("   3. 查看错误文档: https://help.aliyun.com/zh/model-studio/error-code")

    except ImportError:
        print("❌ dashscope 库未安装")
        print("   请运行: pip install dashscope")
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        print()
        print("🔍 可能的原因:")
        print("   1. 网络连接问题")
        print("   2. API Key 格式错误")
        print("   3. 防火墙阻止请求")


if __name__ == "__main__":
    asyncio.run(test_ai_api())
