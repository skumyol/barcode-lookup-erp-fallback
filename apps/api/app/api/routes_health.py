from fastapi import APIRouter
from app.config import settings

router = APIRouter()


@router.get("/health")
def health():
    return {
        "ok": True,
        "version": "0.1.0",
        "default_mode": settings.default_mode,
        "search_provider": settings.search_provider,
        "llm_enabled": settings.enable_llm_judge,
    }


@router.get("/modes")
def modes():
    return {
        "modes": [
            {
                "id": "rule_based",
                "label": "Rule Based",
                "uses_search": True,
                "uses_llm": False,
                "description": "Online search + regex extraction + deterministic scoring.",
            },
            {
                "id": "deepseek_judge",
                "label": "DeepSeek Judge",
                "uses_search": True,
                "uses_llm": True,
                "description": "Online search first, then DeepSeek judges extracted candidates.",
            },
            {
                "id": "qwen_judge",
                "label": "Qwen Judge",
                "uses_search": True,
                "uses_llm": True,
                "description": "Online search first, then Qwen judges extracted candidates.",
            },
            {
                "id": "openrouter_web_search",
                "label": "OpenRouter Web Search",
                "uses_search": True,
                "uses_llm": True,
                "description": "OpenRouter model uses server-side web search.",
            },
            {
                "id": "qwen_web_search",
                "label": "Qwen Web Search",
                "uses_search": True,
                "uses_llm": True,
                "description": "Qwen Responses API with web_search tool.",
            },
        ]
    }
