import json
import re
from dataclasses import dataclass
from typing import Any, Optional, Tuple
from sqlalchemy.orm import Session

from app.database.models import UserSession
from app.utils.config import settings
from app.utils.logger import get_logger

logger = get_logger("research_radar.llm")


@dataclass
class LLMGenerationResult:
    text: str
    is_demo_mode: bool
    provider: str
    fallback_reason: Optional[str] = None


def resolve_active_provider(db: Optional[Session] = None) -> str:
    if db is not None:
        session = db.query(UserSession).filter(UserSession.session_token == "local-default-session").first()
        if session and session.preferred_provider:
            return session.preferred_provider.lower()
    return settings.llm_provider.lower()


def generate_with_configured_llm(
    system_prompt: str,
    user_prompt: str,
    db: Optional[Session] = None,
    temperature: float = 0.2,
) -> Optional[LLMGenerationResult]:
    """Invoke Gemini or Ollama via LangChain; returns None if unavailable so callers can enter demo mode."""
    provider = resolve_active_provider(db)

    if provider == "gemini":
        if not settings.gemini_api_key.strip():
            return None
        try:
            from langchain_core.messages import HumanMessage, SystemMessage
            from langchain_google_genai import ChatGoogleGenerativeAI

            llm = ChatGoogleGenerativeAI(
                model=settings.gemini_model,
                google_api_key=settings.gemini_api_key,
                temperature=temperature,
            )
            response = llm.invoke(
                [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]
            )
            content = response.content if isinstance(response.content, str) else str(response.content)
            return LLMGenerationResult(text=content.strip(), is_demo_mode=False, provider="gemini")
        except Exception as exc:
            logger.warning("Gemini invocation failed, using fallback: %s", exc)
            return None

    if provider == "ollama":
        try:
            from langchain_core.messages import HumanMessage, SystemMessage
            from langchain_ollama import ChatOllama

            llm = ChatOllama(
                model=settings.ollama_model,
                base_url=settings.ollama_base_url,
                temperature=temperature,
            )
            response = llm.invoke(
                [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]
            )
            content = response.content if isinstance(response.content, str) else str(response.content)
            return LLMGenerationResult(text=content.strip(), is_demo_mode=False, provider="ollama")
        except Exception as exc:
            logger.warning("Ollama invocation failed, using fallback: %s", exc)
            return None

    return None


def _parse_json_payload(raw_text: str) -> Optional[Any]:
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned, re.IGNORECASE)
    if fence_match:
        cleaned = fence_match.group(1).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        for opener, closer in [("{", "}"), ("[", "]")]:
            start = cleaned.find(opener)
            end = cleaned.rfind(closer)
            if start != -1 and end != -1 and end > start:
                try:
                    return json.loads(cleaned[start : end + 1])
                except json.JSONDecodeError:
                    continue
    return None


def generate_json_with_llm(
    system_prompt: str,
    user_prompt: str,
    db: Optional[Session] = None,
    temperature: float = 0.2,
) -> Tuple[Optional[Any], bool, str]:
    """Invoke configured LLM and parse JSON output. Returns (data, is_demo_mode, provider)."""
    provider = resolve_active_provider(db)
    llm_res = generate_with_configured_llm(
        system_prompt=system_prompt + "\nRespond with valid JSON only.",
        user_prompt=user_prompt,
        db=db,
        temperature=temperature,
    )
    if llm_res is None:
        return None, True, provider

    parsed = _parse_json_payload(llm_res.text)
    if parsed is None:
        logger.warning("LLM output could not be parsed as JSON; falling back to demo mode.")
        return None, True, provider
    return parsed, False, llm_res.provider
