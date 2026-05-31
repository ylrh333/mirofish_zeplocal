#!/usr/bin/env python3
"""
测试 LLM API 是否可用
"""

import sys
import os

# 添加 backend 目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from app.utils.llm_client import LLMClient
from app.config import Config

def test_api():
    """测试 API 调用"""
    print("=" * 60)
    print("测试 LLM API 配置")
    print("=" * 60)
    print("API Key: 已配置（不打印密钥）" if Config.LLM_API_KEY else "API Key: 未配置")
    print(f"Base URL: {Config.LLM_BASE_URL}")
    print(f"Model: {Config.LLM_MODEL_NAME}")
    print()

    try:
        print("创建 LLM 客户端...")
        client = LLMClient()
        print("✓ 客户端创建成功")
        print()

        print("发送测试请求...")
        messages = [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Say 'Hello, World!' in JSON format with a 'message' field."}
        ]

        response = client.chat_json(messages=messages, temperature=0.3, max_tokens=100)
        print("✓ API 调用成功")
        print(f"响应: {response}")
        print()

        return True

    except Exception as e:
        print(f"✗ API 调用失败")
        print(f"错误类型: {type(e).__name__}")
        print(f"错误信息: {str(e)}")
        print()

        # 检查是否是 503 错误
        if "503" in str(e) or "No available accounts" in str(e):
            print("诊断: API 服务返回 503 错误")
            print("可能原因:")
            print("  1. API key 无效或过期")
            print("  2. API 服务没有可用的账号")
            print("  3. API 服务配置错误")
            print()
            print("建议:")
            print("  1. 检查 API key 是否正确")
            print("  2. 联系 API 服务提供商确认服务状态")
            print("  3. 尝试使用其他 API 服务")

        return False

if __name__ == "__main__":
    success = test_api()
    sys.exit(0 if success else 1)
