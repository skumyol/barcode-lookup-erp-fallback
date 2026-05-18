from app.schemas import LookupResponse, CompareResponse
from app.pipeline.online_lookup import lookup_with_mode
from app.search.query_builder import build_query


async def run_compare(product_name: str, query_word: str | None, modes: list[str]) -> CompareResponse:
    query = build_query(product_name, query_word)
    results = []
    for mode in modes:
        try:
            results.append(await lookup_with_mode(product_name, query_word, mode))
        except Exception as e:
            results.append(
                LookupResponse(
                    mode=mode, product_name=product_name, query=query,
                    barcode=None, confidence=0.0, candidates=[], status="error",
                    source="error", pipeline=[], notes=str(e),
                )
            )
    return CompareResponse(product_name=product_name, query=query, results=results)
