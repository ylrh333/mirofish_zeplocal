"""
LLM Client Wrapper
Unified OpenAI format API calls
Supports Ollama num_ctx parameter to prevent prompt truncation
"""

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Dict, Any, List, Iterable, Tuple
from openai import OpenAI

from ..config import Config


@dataclass(frozen=True)
class _LLMEndpoint:
    api_key: str
    base_url: str
    model: str


class LLMClient:
    """LLM Client"""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout: float = 300.0
    ):
        self.api_key = api_key or Config.LLM_API_KEY
        self.base_url = base_url or Config.LLM_BASE_URL
        self.model = model or Config.LLM_MODEL_NAME
        self.timeout = timeout
        self._endpoints = self._build_endpoints()
        if not self._endpoints:
            raise ValueError("LLM_API_KEY not configured")

        # Ollama context window size — prevents prompt truncation.
        # Read from env OLLAMA_NUM_CTX, default 8192 (Ollama default is only 2048).
        self._num_ctx = int(os.environ.get('OLLAMA_NUM_CTX', '8192'))

    def _build_endpoints(self) -> List[_LLMEndpoint]:
        endpoints: List[_LLMEndpoint] = []

        def add_endpoint(api_key: str, base_url: str, model: str) -> None:
            api_key = (api_key or "").strip()
            base_url = (base_url or "").strip().rstrip("/")
            model = (model or "").strip()
            if not api_key or not base_url or not model:
                return
            endpoint = _LLMEndpoint(api_key=api_key, base_url=base_url, model=model)
            if endpoint not in endpoints:
                endpoints.append(endpoint)

        add_endpoint(self.api_key, self.base_url, self.model)

        openclaw_candidates = self._load_openclaw_candidates()
        for endpoint in openclaw_candidates:
            add_endpoint(endpoint.api_key, endpoint.base_url, endpoint.model)

        return endpoints

    @staticmethod
    def _load_openclaw_candidates() -> List[_LLMEndpoint]:
        """Read local OpenClaw model registry as fallback endpoints."""
        config_path = Path.home() / ".openclaw" / "openclaw.json"
        if not config_path.exists():
            return []

        try:
            data = json.loads(config_path.read_text(encoding="utf-8"))
        except Exception:
            return []

        providers = data.get("models", {}).get("providers", {})
        candidates: List[_LLMEndpoint] = []

        for provider_id, provider in providers.items():
            api_key = provider.get("apiKey") or ""
            base_url = (provider.get("baseUrl") or "").strip().rstrip("/")
            api_type = provider.get("api", "openai-completions")
            if base_url and not base_url.endswith("/v1"):
                base_url = f"{base_url}/v1"
            if not api_key or not base_url:
                continue

            for model in provider.get("models", []):
                model_id = model.get("id")
                if not model_id:
                    continue
                candidates.append(_LLMEndpoint(api_key=api_key, base_url=base_url, model=model_id))

                if provider_id == "anthropic" and ".7" in model_id:
                    alt_model_id = model_id.replace(".7", "-7")
                    if alt_model_id != model_id:
                        candidates.append(_LLMEndpoint(api_key=api_key, base_url=base_url, model=alt_model_id))

        # Deduplicate while preserving order.
        unique: List[_LLMEndpoint] = []
        seen: set[Tuple[str, str, str]] = set()
        for endpoint in candidates:
            key = (endpoint.api_key, endpoint.base_url, endpoint.model)
            if key in seen:
                continue
            seen.add(key)
            unique.append(endpoint)
        return unique

    @staticmethod
    def _is_retryable_error(error: Exception) -> bool:
        message = str(error).lower()
        status_code = getattr(error, "status_code", None)
        if status_code == 429:
            return True
        if "usage_limit_exceeded" in message or "daily_limit_exceeded" in message:
            return True
        if "rate limit" in message:
            return True
        return False

    def _iter_clients(self) -> Iterable[Tuple[_LLMEndpoint, OpenAI]]:
        for endpoint in self._endpoints:
            yield endpoint, OpenAI(
                api_key=endpoint.api_key,
                base_url=endpoint.base_url,
                timeout=self.timeout,
            )

    def _is_ollama(self) -> bool:
        """Check if we're talking to an Ollama server."""
        return '11434' in (self.base_url or '')

    def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 4096,
        response_format: Optional[Dict] = None
    ) -> str:
        """
        Send chat request

        Args:
            messages: Message list
            temperature: Temperature parameter
            max_tokens: Max token count
            response_format: Response format (e.g., JSON mode)

        Returns:
            Model response text
        """
        kwargs = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        if response_format:
            kwargs["response_format"] = response_format

        # For Ollama: pass num_ctx via extra_body to prevent prompt truncation
        if self._is_ollama() and self._num_ctx:
            kwargs["extra_body"] = {
                "options": {"num_ctx": self._num_ctx}
            }

        last_error: Optional[Exception] = None
        for endpoint, client in self._iter_clients():
            try:
                request_kwargs = dict(kwargs)
                request_kwargs["model"] = endpoint.model
                response = client.chat.completions.create(**request_kwargs)
                content = response.choices[0].message.content
                if content is None:
                    content = ""
                else:
                    content = str(content)
                # Some models (like MiniMax M2.5) include <think>thinking content in response, need to remove
                content = re.sub(r'<think>[\s\S]*?</think>', '', content).strip()
                return content
            except Exception as e:
                last_error = e
                if not self._is_retryable_error(e):
                    raise
                continue

        if last_error:
            raise last_error
        raise RuntimeError("No available LLM endpoint")

    def chat_json(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.3,
        max_tokens: int = 4096
    ) -> Dict[str, Any]:
        """
        Send chat request and return JSON

        Args:
            messages: Message list
            temperature: Temperature parameter
            max_tokens: Max token count

        Returns:
            Parsed JSON object
        """
        response = self.chat(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            response_format={"type": "json_object"}
        )
        # Clean markdown code block markers
        cleaned_response = (response or "").strip()
        if not cleaned_response:
            raise ValueError("Empty JSON response from LLM")
        cleaned_response = re.sub(r'^```(?:json)?\s*\n?', '', cleaned_response, flags=re.IGNORECASE)
        cleaned_response = re.sub(r'\n?```\s*$', '', cleaned_response)
        cleaned_response = cleaned_response.strip()

        try:
            return json.loads(cleaned_response)
        except json.JSONDecodeError:
            raise ValueError(f"Invalid JSON format from LLM: {cleaned_response}")

    def embed_texts(
        self,
        texts: List[str],
        model: Optional[str] = None
    ) -> List[List[float]]:
        """
        Generate text embeddings

        Args:
        texts: List of texts to embed
            model: Embedding model name, defaults to configured model

        Returns:
            List of embedding vectors
        """
        if not texts:
            return []

        embedding_model = model or Config.EMBEDDING_MODEL_NAME

        try:
            last_error: Optional[Exception] = None
            for endpoint, client in self._iter_clients():
                try:
                    response = client.embeddings.create(
                        model=embedding_model,
                        input=texts
                    )
                    return [item.embedding for item in response.data]
                except Exception as e:
                    last_error = e
                    if not self._is_retryable_error(e):
                        raise
                    continue
            raise RuntimeError(f"Embedding API call failed after fallback attempts: {last_error}") from last_error
        except Exception as e:
            raise RuntimeError(f"Embedding API call failed: {e}") from e
