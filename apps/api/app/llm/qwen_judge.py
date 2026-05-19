import httpx
from app.schemas import BarcodeCandidate, LookupResponse, PipelineEvent
from app.llm.prompts import build_judge_prompt, parse_model_json, response_from_candidates
from app.config import settings


async def qwen_judge(
    product_name: str, query: str, candidates: list[BarcodeCandidate], results: list[dict], pipeline: list[PipelineEvent]
) -> LookupResponse:
    if not settings.dashscope_api_key:
        return response_from_candidates(
            "qwen_judge", product_name, query, candidates, settings.min_confidence, "online_search",
            pipeline + [PipelineEvent(stage="llm_judge", status="skipped", detail="DASHSCOPE_API_KEY missing.")],
            notes="Qwen/DashScope API key not configured.",
        )

    prompt = build_judge_prompt(product_name, query, candidates, results)
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            r = await client.post(
                f"{settings.qwen_responses_base_url}/chat/completions",
                headers={"Authorization": f"Bearer {settings.dashscope_api_key}", "Content-Type": "application/json"},
                json={
                    "model": settings.qwen_model,
                    "messages": [
                        {"role": "system", "content": "You are a strict JSON barcode adjudicator. Choose only from candidate_barcodes."},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0,
                    "response_format": {"type": "json_object"},
                },
            )
            r.raise_for_status()
            data = r.json()
        choice = data.get("choices", [{}])[0]
        msg = choice.get("message", {}) if isinstance(choice, dict) else {}
        text = msg.get("content") or ""
        llm_output = parse_model_json(text) if text else {}
    except Exception as e:
        return response_from_candidates(
            "qwen_judge", product_name, query, candidates, settings.min_confidence, "online_search",
            pipeline + [PipelineEvent(stage="llm_judge", status="error", detail=str(e))],
            notes=f"Qwen judge error: {e}",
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
        PipelineEvent(stage="llm_judge", status=llm_status, detail=f"Qwen: {llm_output.get('reason', '')}", score=llm_confidence)
    )

    return LookupResponse(
        mode="qwen_judge",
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
