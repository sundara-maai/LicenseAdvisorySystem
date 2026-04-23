"""
LLM provider abstraction.

Supports three providers switchable via LLM_PROVIDER env var:
  - openai    (GPT-4o, GPT-4o-mini)
  - k2think   (K2Think API — OpenAI-compatible endpoint)
  - ollama    (local models: llama3.2, llama3.1, mistral, etc.)

Uses langchain's init_chat_model for provider-agnostic model creation,
exactly as done in deep-agents-from-scratch.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

# Load .env so this module works even when imported directly (e.g. in tests)
try:
    from dotenv import load_dotenv
    _root = Path(__file__).parent.parent.parent.parent  # project root
    _env = _root / ".env"
    if _env.exists():
        load_dotenv(_env, override=False)
except ImportError:
    pass

from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel


@lru_cache(maxsize=4)
def get_llm(
    provider: str | None = None,
    model: str | None = None,
    temperature: float = 0.0,
) -> BaseChatModel:
    """
    Return a cached LangChain chat model for the given provider.

    Provider resolution order:
      1. Explicit `provider` argument
      2. LLM_PROVIDER environment variable
      3. Default: openai
    """
    resolved_provider = provider or os.getenv("LLM_PROVIDER", "openai").lower()

    if resolved_provider == "openai":
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise EnvironmentError(
                "LLM_PROVIDER=openai but OPENAI_API_KEY is not set.\n"
                "Either set OPENAI_API_KEY in your .env file, or switch provider:\n"
                "  LLM_PROVIDER=k2think  (with K2THINK_API_KEY=...)\n"
                "  LLM_PROVIDER=ollama   (no API key needed)"
            )
        resolved_model = model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        return init_chat_model(
            model=f"openai:{resolved_model}",
            temperature=temperature,
        )

    elif resolved_provider == "k2think":
        # K2Think is OpenAI-compatible — use langchain-openai with custom base URL
        from langchain_openai import ChatOpenAI
        api_key = os.getenv("K2THINK_API_KEY")
        if not api_key:
            raise EnvironmentError(
                "LLM_PROVIDER=k2think but K2THINK_API_KEY is not set.\n"
                "Add this to your .env file:\n"
                "  K2THINK_API_KEY=IFM-..."
            )
        return ChatOpenAI(
            model=model or os.getenv("K2THINK_MODEL", "MBZUAI-IFM/K2-Think-v2"),
            openai_api_key=api_key,
            openai_api_base=os.getenv("K2THINK_BASE_URL", "https://api.k2think.ai/v1"),
            temperature=temperature,
        )

    elif resolved_provider == "ollama":
        resolved_model = model or os.getenv("OLLAMA_MODEL", "gemma4")
        base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        # Use ChatOllama directly so we can pass base_url
        try:
            from langchain_ollama import ChatOllama
            return ChatOllama(
                model=resolved_model,
                base_url=base_url,
                temperature=temperature,
            )
        except ImportError:
            # Fallback: langchain_community ChatOllama
            from langchain_community.chat_models import ChatOllama as CommunityChatOllama
            return CommunityChatOllama(
                model=resolved_model,
                base_url=base_url,
                temperature=temperature,
            )

    elif resolved_provider == "anthropic":
        resolved_model = model or os.getenv("ANTHROPIC_MODEL", "claude-3-5-haiku-latest")
        return init_chat_model(
            model=f"anthropic:{resolved_model}",
            temperature=temperature,
        )

    else:
        raise ValueError(
            f"Unknown LLM_PROVIDER '{resolved_provider}'. "
            "Choose: openai | k2think | ollama | anthropic"
        )


def get_main_llm() -> BaseChatModel:
    """Main orchestrator LLM — full reasoning capability."""
    return get_llm()


def get_fast_llm() -> BaseChatModel:
    """Fast LLM for sub-agents and summarisation tasks."""
    provider = os.getenv("LLM_PROVIDER", "openai").lower()
    if provider == "openai":
        return get_llm(model="gpt-4o-mini")
    return get_llm()  # fallback to main for other providers
