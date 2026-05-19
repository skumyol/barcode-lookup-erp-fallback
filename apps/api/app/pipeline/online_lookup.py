import time
from app.config import settings
from app.schemas import BarcodeCandidate, LookupResponse, PipelineEvent
from app.search.provider_router import search_web
from app.search.query_builder import build_query, build_queries
from app.barcode.scorer import extract_barcodes, score_candidate, classify_barcode, is_valid_ean13
from app.llm.prompts import response_from_candidates
from app.pipeline.trace import event
from app.erp.client import query_erp_product


def candidates_from_results(product_name: str, results: list[dict]) -> list[BarcodeCandidate]:
    barcode_counts: dict[str, int] = {}
    for r in results:
        blob = " ".join([r.get("title") or "", r.get("snippet") or "", r.get("url") or ""])
        for barcode in extract_barcodes(blob):
            barcode_counts[barcode] = barcode_counts.get(barcode, 0) + 1

    scored: dict[str, BarcodeCandidate] = {}
    for rank, r in enumerate(results):
        blob = " ".join([r.get("title") or "", r.get("snippet") or "", r.get("url") or ""])
        for barcode in extract_barcodes(blob):
            bt = classify_barcode(barcode)
            valid = is_valid_ean13(barcode) if bt == "EAN13" else None
            s, breakdown = score_candidate(
                barcode, product_name, r.get("title"), r.get("snippet"), rank,
                barcode_type=bt, valid_checksum=valid,
                occurrence_count=barcode_counts.get(barcode, 1),
            )
            old = scored.get(barcode)
            if old is None or s > old.score:
                scored[barcode] = BarcodeCandidate(
                    barcode=barcode, barcode_type=bt, valid_checksum=valid,
                    score=s, score_breakdown=breakdown, source="online_search",
                    source_title=r.get("title"), source_url=r.get("url"), snippet=r.get("snippet"),
                )
    return sorted(scored.values(), key=lambda c: c.score, reverse=True)


async def external_lookup(
    product_name: str, query_word: str | None, mode: str, pipeline_prefix: list[PipelineEvent] | None = None
) -> LookupResponse:
    pipeline = list(pipeline_prefix or [])
    queries = build_queries(product_name, query_word)
    primary_query = queries[0]

    all_results: list[dict] = []
    query_attempts: list[dict] = []
    candidates: list[BarcodeCandidate] = []

    for i, q in enumerate(queries):
        t0 = time.monotonic()
        results = await search_web(q, settings.max_results)
        elapsed_ms = int((time.monotonic() - t0) * 1000)
        query_attempts.append({"query": q, "results_count": len(results), "latency_ms": elapsed_ms})
        all_results.extend(results)
        if results:
            candidates = candidates_from_results(product_name, all_results)
            if candidates:
                pipeline.append(event("query_build", "completed", f"Query variant {i+1}/{len(queries)} produced {len(candidates)} candidate(s).", latency_ms=elapsed_ms))
                break
            pipeline.append(event("query_build", "completed", f"Query variant {i+1}/{len(queries)}: {len(results)} results, 0 candidates.", latency_ms=elapsed_ms))
        else:
            pipeline.append(event("query_build", "completed", f"Query variant {i+1}/{len(queries)}: no results.", latency_ms=elapsed_ms))

    if candidates:
        pipeline.append(event("candidate_extraction", "completed", f"Extracted {len(candidates)} barcode candidate(s).", score=candidates[0].score))
    else:
        pipeline.append(event("candidate_extraction", "completed", "No barcode candidates found."))

    return response_from_candidates(mode, product_name, primary_query, candidates, settings.min_confidence, "online_search", pipeline)


async def auto_lookup(product_name: str, query_word: str | None) -> LookupResponse:
    erp_candidates, erp_events = await query_erp_product(product_name)
    if erp_candidates:
        return response_from_candidates(
            "auto", product_name, None, erp_candidates, settings.min_confidence, "erp",
            erp_events + [event("decision", "returned_from_erp", "ERP result found, external pipeline was not initiated.", score=erp_candidates[0].score)],
            notes="Returned from ERP.",
        )
    return await external_lookup(
        product_name, query_word, "auto",
        erp_events + [event("decision", "fallback_started", "ERP did not return a product; initiating online barcode pipeline.")],
    )


async def lookup_with_mode(product_name: str, query_word: str | None, mode: str | None) -> LookupResponse:
    mode = (mode or settings.default_mode or "rule_based").lower()
    query = build_query(product_name, query_word)

    if mode == "auto":
        return await auto_lookup(product_name, query_word)
    if mode == "rule_based":
        return await external_lookup(product_name, query_word, "rule_based", [event("mode", "selected", "rule_based: online search + regex + scoring.")])
    if mode == "openrouter_web_search":
        from app.llm.openrouter import openrouter_web_search
        return await openrouter_web_search(product_name, query)
    if mode == "qwen_web_search":
        from app.llm.qwen import qwen_web_search
        return await qwen_web_search(product_name, query)

    if mode in ("deepseek_judge", "openrouter_judge", "qwen_judge"):
        base_result = await external_lookup(product_name, query_word, mode, [event("mode", "selected", f"{mode}: will run LLM judge on candidates.")])
        if base_result.status == "matched" or not base_result.candidates:
            return base_result
        from app.llm.router import judge_candidates
        return await judge_candidates(mode, product_name, base_result.query or "", base_result.candidates, [], base_result.pipeline)

    raise RuntimeError(f"Unsupported mode: {mode}")
