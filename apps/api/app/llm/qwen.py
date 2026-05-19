# qwen_web_search now routes through OpenRouter (legacy native DashScope endpoint is preserved in config but unused)
import httpx
from app.schemas import BarcodeCandidate, LookupResponse, PipelineEvent
from app.barcode.scorer import classify_barcode, is_valid_ean13
from app.config import settings


async def qwen_web_search(product_name: str, query: str) -> LookupResponse:
    if not settings.openrouter_api_key:
        return LookupResponse(
            mode="qwen_web_search", product_name=product_name, query=query,
            barcode=None, confidence=0.0, candidates=[], status="error",
            source="online_search",
            pipeline=[PipelineEvent(stage="qwen_web_search", status="error", detail="OPENROUTER_API_KEY missing.")],
            notes="Configure OPENROUTER_API_KEY to enable this mode.",
        )

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            r = await client.post(
                f"{settings.openrouter_base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.openrouter_api_key}",
                    "Content-Type": "application/json",
                    "HTTP-Referer": "http://localhost",
                    "X-Title": "Barcode Lookup",
                },
                json={
                    "model": settings.openrouter_qwen_search_model,
                    "messages": [
                        {"role": "system", "content": "Return strict JSON only. Do not invent barcodes. Format: {\"barcode\":\"...\",\"source_title\":\"...\",\"barcode_type\":\"EAN13\",\"confidence\":0.95}"},
                        {"role": "user", "content": f"Find barcode for: {product_name}"},
                    ],
                    "tools": [{"type": "openrouter:web_search", "parameters": {"max_results": 5}}],
                    "temperature": 0,
                    "response_format": {"type": "json_object"},
                },
            )
            r.raise_for_status()
            data = r.json()
    except Exception as e:
        return LookupResponse(
            mode="qwen_web_search", product_name=product_name, query=query,
            barcode=None, confidence=0.0, candidates=[], status="error",
            source="online_search",
            pipeline=[PipelineEvent(stage="qwen_web_search", status="error", detail=str(e))],
            notes=f"OpenRouter (Qwen) web search error: {e}",
        )

    from app.llm.prompts import parse_model_json

    choice = data.get("choices", [{}])[0]
    msg = choice.get("message", {}) if isinstance(choice, dict) else {}
    text = msg.get("content") or ""

    llm_output = parse_model_json(text) if text else {}

    barcode = llm_output.get("barcode")
    barcode_type = classify_barcode(barcode) if barcode else None
    valid_checksum = is_valid_ean13(barcode) if barcode and barcode_type == "EAN13" else None
    score = 0.85 if barcode and valid_checksum else (0.5 if barcode else 0.0)

    candidates = []
    if barcode:
        candidates = [
            BarcodeCandidate(
                barcode=barcode, barcode_type=barcode_type, valid_checksum=valid_checksum,
                score=score, source="online_search",
                source_title=llm_output.get("source_title"),
            )
        ]

    return LookupResponse(
        mode="qwen_web_search", product_name=product_name, query=query,
        barcode=barcode, confidence=score,
        status="matched" if score >= settings.min_confidence else "not_found",
        source="online_search",
        candidates=candidates,
        pipeline=[PipelineEvent(stage="qwen_web_search", status="completed", detail="OpenRouter (Qwen) web search completed.")],
        raw_model_output=llm_output,
    )
