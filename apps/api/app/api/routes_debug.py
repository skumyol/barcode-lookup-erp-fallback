from fastapi import APIRouter, HTTPException

from app.config import settings
from app.schemas import SearchTestRequest, ExtractBarcodesRequest, ScoreCandidatesRequest, SearchResult, BarcodeCandidate
from app.search.provider_router import serper_search, google_cse_search, serpapi_search, mock_search
from app.search.query_builder import normalize_search_results
from app.barcode.scorer import extract_barcodes, score_candidate, classify_barcode, is_valid_ean13

router = APIRouter()


@router.post("/search/test")
async def debug_search(req: SearchTestRequest):
    provider = (req.provider or settings.search_provider).lower()
    provider_map = {
        "serper": serper_search, "google_cse": google_cse_search,
        "serpapi": serpapi_search, "mock": mock_search,
    }
    if provider not in provider_map:
        raise HTTPException(400, f"Unknown provider: {provider}. Available: {list(provider_map.keys())}")
    try:
        results = await provider_map[provider](req.query, req.max_results)
    except Exception as e:
        raise HTTPException(502, str(e))
    normalized = normalize_search_results(results, provider)
    return {"provider": provider, "query": req.query, "results": [r.model_dump() for r in normalized], "count": len(normalized)}


@router.post("/debug/extract-barcodes")
async def debug_extract_barcodes(req: ExtractBarcodesRequest):
    barcodes = extract_barcodes(req.text)
    classified = [{"barcode": b, "type": classify_barcode(b)} for b in barcodes]
    return {"input_length": len(req.text), "barcodes": classified, "count": len(barcodes)}


@router.post("/debug/score-candidates")
async def debug_score_candidates(req: ScoreCandidatesRequest):
    results = []
    for i, sr in enumerate(req.search_results):
        blob = " ".join(filter(None, [sr.title, sr.snippet, sr.url]))
        seen: dict[str, int] = {}
        for b in extract_barcodes(blob):
            seen[b] = seen.get(b, 0) + 1

        for barcode, occ in seen.items():
            bt = classify_barcode(barcode)
            valid = is_valid_ean13(barcode) if bt == "EAN13" else None
            s, breakdown = score_candidate(
                barcode, req.product_name, sr.title, sr.snippet, i,
                barcode_type=bt, valid_checksum=valid, occurrence_count=occ,
            )
            results.append(
                BarcodeCandidate(
                    barcode=barcode, barcode_type=bt, valid_checksum=valid,
                    score=s, score_breakdown=breakdown, source="debug",
                    source_title=sr.title, source_url=sr.url, snippet=sr.snippet,
                )
            )
    results.sort(key=lambda c: c.score, reverse=True)
    return {"product_name": req.product_name, "candidates": [r.model_dump() for r in results], "count": len(results)}
