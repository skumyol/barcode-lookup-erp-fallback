import httpx
from app.schemas import BarcodeCandidate, LookupResponse, PipelineEvent
from app.barcode.scorer import classify_barcode, is_valid_ean13
from app.config import settings


async def qwen_web_search(product_name: str, query: str) -> LookupResponse:
    if not settings.dashscope_api_key:
        return LookupResponse(
            mode="qwen_web_search", product_name=product_name, query=query,
            barcode=None, confidence=0.0, candidates=[], status="error",
            source="online_search",
            pipeline=[PipelineEvent(stage="qwen_web_search", status="error", detail="DASHSCOPE_API_KEY missing.")],
            notes="Configure DASHSCOPE_API_KEY to enable this mode.",
        )

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            r = await client.post(
                f"{settings.qwen_responses_base_url}/responses",
                headers={"Authorization": f"Bearer {settings.dashscope_api_key}", "Content-Type": "application/json"},
                json={
                    "model": settings.qwen_model,
                    "input": [
                        {"role": "system", "content": [{"type": "input_text", "text": "Return strict JSON only. Do not invent barcodes. Format: {\"barcode\":\"...\",\"source_title\":\"...\",\"barcode_type\":\"EAN13\",\"confidence\":0.95}"}]},
                        {"role": "user", "content": [{"type": "input_text", "text": f"Find barcode for: {product_name}"}]},
                    ],
                    "tools": [{"type": "web_search"}],
                    "temperature": 0,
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
            notes=f"Qwen web search error: {e}",
        )

    from app.llm.prompts import parse_model_json

    output = data.get("output", [{}])[0] if data.get("output") else {}
    content = output.get("content", [{}])
    text = ""
    for item in content:
        if isinstance(item, dict) and item.get("type") == "output_text":
            text = item.get("text", "")
            break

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
        pipeline=[PipelineEvent(stage="qwen_web_search", status="completed", detail="Qwen web search completed.")],
        raw_model_output=llm_output,
    )
