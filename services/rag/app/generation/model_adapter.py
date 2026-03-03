"""
LLM adapter pattern — supports OpenAI and Google Gemini.
Active provider is fetched from the identity service at query time,
enabling zero-restart model switching (FR4.0).
"""
from __future__ import annotations

import abc
from typing import List, Optional

import httpx
from openai import OpenAI
from ..config import settings
from ..utils.logger import get_logger

logger = get_logger(__name__)


class LLMAdapter(abc.ABC):
    """Abstract LLM adapter interface."""

    @abc.abstractmethod
    def complete(self, system_prompt: str, user_prompt: str) -> str:
        ...


class OpenAIAdapter(LLMAdapter):
    def __init__(self, model: str):
        self._client = OpenAI(api_key=settings.openai_api_key)
        self._model = model

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        response = self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
            max_tokens=1500,
        )
        return response.choices[0].message.content or ""


class GeminiAdapter(LLMAdapter):
    def __init__(self, model: str):
        import google.generativeai as genai
        genai.configure(api_key=settings.gemini_api_key)
        self._model_name = model
        self._genai = genai

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        import google.generativeai as genai
        model = genai.GenerativeModel(
            model_name=self._model_name,
            system_instruction=system_prompt,
        )
        response = model.generate_content(user_prompt)
        return response.text or ""


def get_active_adapter() -> LLMAdapter:
    """
    Fetch active model config from identity service and return the correct adapter.
    Falls back to OpenAI defaults if identity service is unreachable.
    """
    try:
        with httpx.Client(timeout=3.0) as client:
            resp = client.get(f"{settings.identity_service_url}/_internal/model-config")
            if resp.status_code == 200:
                config = resp.json()
                provider = config.get("provider", "openai")
                model_name = config.get("modelName", settings.openai_chat_model)
                logger.debug("Active model: %s/%s", provider, model_name)
            else:
                provider = "openai"
                model_name = settings.openai_chat_model
    except Exception as exc:
        logger.warning("Could not reach identity service for model config: %s", exc)
        provider = "openai"
        model_name = settings.openai_chat_model

    if provider == "gemini":
        return GeminiAdapter(model_name)
    return OpenAIAdapter(model_name)
