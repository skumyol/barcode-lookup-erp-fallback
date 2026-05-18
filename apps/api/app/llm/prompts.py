import json
import re
from app.schemas import BarcodeCandidate, LookupResponse, PipelineEvent


def build_judge_prompt(product_name: str, query: str, candidates: list[BarcodeCandidate], results: list[dict]) -> str:
    return json.dumps(
        {
            "task": "Select the most likely barcode/GTIN for the Turkish product name.",
            "rules": [
                "Return JSON only.",
                "Only choose a barcode from candidate_barcodes.",
                "If evidence is weak or ambiguous, return status='review'.",
            ],
            "product_name": product_name,
            "query": query,
            "candidate_barcodes": [c.model_dump() for c in candidates],
            "search_results": results[:8],
            "output_schema": {
                "barcode": "string or null",
                "confidence": "0 to 1",
                "status": "matched | review | not_found",
                "reason": "short explanation",
            },
        },
        ensure_ascii=False,
    )


def parse_model_json(text: str) -> dict:
    if not text or not isinstance(text, str):
        return {}
    text = text.strip()
    # Strip markdown fence
    if text.startswith("```"):
        # Remove opening fence line
        lines = text.splitlines()
        if lines and lines[0].strip().startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
        if text.lower().startswith("json"):
            text = text[4:].strip()
    # Extract outermost JSON object
    start, end = text.find("{"), text.rfind("}")
    if start >= 0 and end >= start:
        text = text[start : end + 1]
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Last resort: find first JSON object via regex
        m = re.search(r"\{.*\}", text, re.DOTALL)
        if m:
            try:
                return json.loads(m.group())
            except json.JSONDecodeError:
                pass
        return {}


def response_from_candidates(
    mode: str,
    product_name: str,
    query: str | None,
    candidates: list[BarcodeCandidate],
    min_confidence: float,
    source: str,
    pipeline: list[PipelineEvent],
    notes: str | None = None,
    raw_model_output: dict | None = None,
) -> LookupResponse:
    top = candidates[0] if candidates else None
    if top and top.score >= min_confidence:
        status, barcode, confidence = "matched", top.barcode, top.score
    elif top:
        status, barcode, confidence = "review", top.barcode, top.score
    else:
        status, barcode, confidence = "not_found", None, 0.0

    return LookupResponse(
        mode=mode,
        product_name=product_name,
        query=query,
        barcode=barcode,
        confidence=confidence,
        candidates=candidates[:5],
        status=status,
        source=source,
        pipeline=pipeline,
        notes=notes,
        raw_model_output=raw_model_output,
    )
