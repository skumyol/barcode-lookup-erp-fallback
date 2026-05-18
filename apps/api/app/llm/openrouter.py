import httpx
from app.schemas import BarcodeCandidate, LookupResponse, PipelineEvent
from app.llm.prompts import build_judge_prompt, parse_model_json, response_from_candidates
from app.barcode.scorer import classify_barcode, is_valid_ean13
from app.config import settings


async def openrouter_judge(
    product_name: str, query: str, candidates: list[BarcodeCandidate], results: list[dict], pipeline: list[PipelineEvent]
) -> LookupResponse:
    if not settings.openrouter_api_key:
        return response_from_candidates(
            "openrouter_judge", product_name, query, candidates, settings.min_confidence, "online_search",
            pipeline + [PipelineEvent(stage="llm_judge", status="skipped", detail="OPENROUTER_API_KEY missing.")],
            notes="OpenRouter API key not configured.",
        )

    prompt = build_judge_prompt(product_name, query, candidates, results)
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
                    "model": settings.openrouter_judge_model,
                    "messages": [
                        {"role": "system", "content": "Return strict JSON only. Choose only from candidate_barcodes."},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0,
                    "response_format": {"type": "json_object"},
                },
            )
            r.raise_for_status()
            data = r.json()
        llm_output = parse_model_json(data["choices"][0]["message"]["content"])
    except Exception as e:
        return response_from_candidates(
            "openrouter_judge", product_name, query, candidates, settings.min_confidence, "online_search",
            pipeline + [PipelineEvent(stage="llm_judge", status="error", detail=str(e))],
            notes=f"OpenRouter API error: {e}",
        )

    valid_barcodes = {c.barcode for c in candidates}
    if llm_output.get("barcode") and llm_output["barcode"] not in valid_barcodes:
        llm_output["barcode"] = None
        llm_output["status"] = "review"
        llm_output["reason"] = "LLM invented a barcode not in the extracted candidates."

    llm_barcode = llm_output.get("barcode")
    llm_confidence = llm_output.get("confidence", 0.0)
    llm_status = llm_output.get("status", "review")

    pipeline.append(
        PipelineEvent(stage="llm_judge", status=llm_status, detail=f"OpenRouter: {llm_output.get('reason', '')}", score=llm_confidence)
    )

    return LookupResponse(
        mode="openrouter_judge",
        product_name=product_name,
        query=query,
        barcode=llm_barcode,
        confidence=llm_confidence,
        candidates=candidates[:5],
        status=llm_status,
        source="online_search",
        pipeline=pipeline,
        raw_model_output=llm_output,
    )


async def openrouter_web_search(product_name: str, query: str) -> LookupResponse:
    if not settings.openrouter_api_key:
        return LookupResponse(
            mode="openrouter_web_search", product_name=product_name, query=query,
            barcode=None, confidence=0.0, candidates=[], status="error",
            source="online_search",
            pipeline=[PipelineEvent(stage="openrouter_web_search", status="error", detail="OPENROUTER_API_KEY missing.")],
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
                    "model": settings.openrouter_search_model,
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
            mode="openrouter_web_search", product_name=product_name, query=query,
            barcode=None, confidence=0.0, candidates=[], status="error",
            source="online_search",
            pipeline=[PipelineEvent(stage="openrouter_web_search", status="error", detail=str(e))],
            notes=f"OpenRouter web search error: {e}",
        )

    choice = data.get("choices", [{}])[0]
    msg = choice.get("message", {}) if isinstance(choice, dict) else {}
    content = msg.get("content") or "{}"
    llm_output = parse_model_json(content)

    # Enrich raw_model_output with reasoning and citations for frontend display
    raw_model_output: dict = dict(llm_output)
    if msg.get("reasoning"):
        raw_model_output["_reasoning"] = msg["reasoning"]
    annotations = msg.get("annotations", [])
    citations = []
    for a in annotations:
        if isinstance(a, dict) and a.get("type") == "url_citation":
            uc = a.get("url_citation", {})
            if uc.get("url"):
                citations.append({"url": uc["url"], "title": uc.get("title", "")})
    if citations:
        raw_model_output["_citations"] = citations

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
        mode="openrouter_web_search", product_name=product_name, query=query,
        barcode=barcode, confidence=score,
        status="matched" if score >= settings.min_confidence else "not_found",
        source="online_search",
        candidates=candidates,
        pipeline=[PipelineEvent(stage="openrouter_web_search", status="completed", detail="OpenRouter web search completed.")],
        raw_model_output=raw_model_output,
    )
