"""
运行时配置接口

用于在不重启后端的情况下切换 LLM 模型。
"""

import json
import os
from pathlib import Path
from typing import Any, Dict, List

from flask import jsonify, request

from . import config_bp
from ..config import Config
from ..utils.llm_client import LLMClient
from ..utils.logger import get_logger

logger = get_logger("mirofish.api.config")


def _normalize_base_url(base_url: str, api_type: str = "openai-completions") -> str:
    base_url = (base_url or "").rstrip("/")
    if not base_url.endswith("/v1"):
        return f"{base_url}/v1"
    return base_url


def _openclaw_models() -> List[Dict[str, Any]]:
    """从 OpenClaw 配置读取本机可用模型，不返回密钥。"""
    path = Path.home() / ".openclaw" / "openclaw.json"
    if not path.exists():
        return []

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        logger.warning(f"读取 OpenClaw 模型配置失败: {e}")
        return []

    providers = data.get("models", {}).get("providers", {})
    options: List[Dict[str, Any]] = []
    for provider_id, provider in providers.items():
        api_type = provider.get("api", "openai-completions")
        base_url = _normalize_base_url(provider.get("baseUrl", ""), api_type)
        api_key = provider.get("apiKey") or ""
        if not base_url or not api_key:
            continue

        for model in provider.get("models", []):
            model_id = model.get("id")
            if not model_id:
                continue
            if provider_id == "anthropic":
                model_id = model_id.replace(".7", "-7")
            options.append(
                {
                    "id": f"{provider_id}/{model_id}",
                    "provider": provider_id,
                    "model": model_id,
                    "name": model.get("name") or model_id,
                    "base_url": base_url,
                    "api_type": api_type,
                    "has_key": True,
                }
            )

        # 部分 OpenAI 兼容接口历史上使用短横线模型名。
        if provider_id == "anthropic":
            existing = {o["model"] for o in options if o["provider"] == provider_id}
            for model_id, name in [
                ("claude-sonnet-4-7", "Claude Sonnet 4.7"),
                ("claude-opus-4-7", "Claude Opus 4.7"),
            ]:
                if model_id not in existing:
                    options.append(
                        {
                            "id": f"{provider_id}/{model_id}",
                            "provider": provider_id,
                            "model": model_id,
                            "name": name,
                            "base_url": base_url,
                            "api_type": api_type,
                            "has_key": True,
                        }
                    )

    return options


def _option_key(option: Dict[str, Any]) -> str:
    return f"{option.get('provider')}/{option.get('model')}"


def _find_option(provider: str, model: str) -> Dict[str, Any] | None:
    wanted = f"{provider}/{model}"
    for option in _openclaw_models():
        if _option_key(option) == wanted:
            return option
    return None


def _provider_api_key(provider: str) -> str:
    path = Path.home() / ".openclaw" / "openclaw.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    return data["models"]["providers"][provider]["apiKey"]


def _active_config() -> Dict[str, Any]:
    return {
        "model": Config.LLM_MODEL_NAME,
        "base_url": Config.LLM_BASE_URL,
        "graph_backend": Config.GRAPH_BACKEND,
        "embedding_model": Config.EMBEDDING_MODEL_NAME,
    }


@config_bp.route("/llm", methods=["GET"])
def get_llm_config():
    """获取当前模型与可切换模型列表。"""
    return jsonify(
        {
            "success": True,
            "data": {
                "active": _active_config(),
                "models": _openclaw_models(),
            },
        }
    )


@config_bp.route("/llm", methods=["POST"])
def switch_llm_config():
    """切换当前 Flask 进程使用的 LLM。"""
    data = request.get_json() or {}
    provider = (data.get("provider") or "").strip()
    model = (data.get("model") or "").strip()

    if not provider or not model:
        return jsonify({"success": False, "error": "provider 和 model 必填"}), 400

    option = _find_option(provider, model)
    if not option:
        return jsonify({"success": False, "error": f"未找到模型配置: {provider}/{model}"}), 404

    try:
        api_key = _provider_api_key(provider)
    except Exception as e:
        return jsonify({"success": False, "error": f"读取模型密钥失败: {e}"}), 500

    Config.LLM_API_KEY = api_key
    Config.LLM_BASE_URL = option["base_url"]
    Config.LLM_MODEL_NAME = model

    os.environ["LLM_API_KEY"] = api_key
    os.environ["LLM_BASE_URL"] = option["base_url"]
    os.environ["LLM_MODEL_NAME"] = model

    # 未单独配置 embedding 时，保持 embedding 走当前 LLM 网关。
    if not os.environ.get("EMBEDDING_API_KEY"):
        Config.EMBEDDING_API_KEY = api_key
    if not os.environ.get("EMBEDDING_BASE_URL"):
        Config.EMBEDDING_BASE_URL = option["base_url"]

    logger.info(f"已切换 LLM: provider={provider}, model={model}, base_url={option['base_url']}")
    return jsonify({"success": True, "data": {"active": _active_config()}})


@config_bp.route("/llm/test", methods=["POST"])
def test_llm_config():
    """用当前模型做一次最小调用，验证额度和网关是否可用。"""
    try:
        client = LLMClient(timeout=60)
        content = client.chat(
            messages=[
                {"role": "system", "content": "You are a terse assistant."},
                {"role": "user", "content": "Reply with exactly: OK"},
            ],
            temperature=0,
            max_tokens=16,
        )
        return jsonify(
            {
                "success": True,
                "data": {
                    "active": _active_config(),
                    "reply": content,
                },
            }
        )
    except Exception as e:
        logger.warning(f"LLM 测试失败: {e}")
        return jsonify({"success": False, "error": str(e), "data": {"active": _active_config()}}), 500
