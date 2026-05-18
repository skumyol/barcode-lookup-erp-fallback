import httpx
from app.config import settings


async def serper_search(query: str, max_results: int) -> list[dict]:
    if not settings.serper_api_key:
        raise RuntimeError("SERPER_API_KEY is missing")
    async with httpx.AsyncClient(timeout=settings.search_timeout_seconds) as client:
        r = await client.post(
            "https://google.serper.dev/search",
            headers={"X-API-KEY": settings.serper_api_key, "Content-Type": "application/json"},
            json={"q": query, "gl": settings.search_locale_gl, "hl": settings.search_locale_hl, "num": max_results},
        )
        r.raise_for_status()
        data = r.json()
    return [{"title": i.get("title"), "url": i.get("link"), "snippet": i.get("snippet")} for i in data.get("organic", [])[:max_results]]


async def google_cse_search(query: str, max_results: int) -> list[dict]:
    if not settings.google_cse_api_key or not settings.google_cse_id:
        raise RuntimeError("GOOGLE_CSE_API_KEY or GOOGLE_CSE_ID is missing")
    async with httpx.AsyncClient(timeout=settings.search_timeout_seconds) as client:
        r = await client.get(
            "https://www.googleapis.com/customsearch/v1",
            params={
                "key": settings.google_cse_api_key,
                "cx": settings.google_cse_id,
                "q": query,
                "num": min(max_results, 10),
                "gl": settings.search_locale_gl,
                "hl": settings.search_locale_hl,
            },
        )
        r.raise_for_status()
        data = r.json()
    return [{"title": i.get("title"), "url": i.get("link"), "snippet": i.get("snippet")} for i in data.get("items", [])[:max_results]]


async def serpapi_search(query: str, max_results: int) -> list[dict]:
    if not settings.serpapi_api_key:
        raise RuntimeError("SERPAPI_API_KEY is missing")
    async with httpx.AsyncClient(timeout=settings.search_timeout_seconds) as client:
        r = await client.get(
            "https://serpapi.com/search",
            params={
                "engine": "google",
                "q": query,
                "api_key": settings.serpapi_api_key,
                "google_domain": "google.com.tr",
                "hl": settings.search_locale_hl,
                "gl": settings.search_locale_gl,
                "num": min(max_results, 10),
            },
        )
        r.raise_for_status()
        data = r.json()
    return [{"title": i.get("title"), "url": i.get("link"), "snippet": i.get("snippet")} for i in data.get("organic_results", [])[:max_results]]


async def mock_search(query: str, max_results: int) -> list[dict]:
    # Demo fallback: returns a generic result referencing the query.
    # For real usage, configure a search provider (serper/google_cse/serpapi).
    return [
        {
            "title": f"{query} - Ürün Arama Sonucu",
            "url": "https://example.com/product",
            "snippet": f"Barkod: 8690504008699 {query}",
        }
    ][:max_results]


async def search_web(query: str, max_results: int | None = None) -> list[dict]:
    max_n = max_results if max_results is not None else settings.max_results
    provider = settings.search_provider.lower()
    if provider == "serper":
        return await serper_search(query, max_n)
    if provider == "google_cse":
        return await google_cse_search(query, max_n)
    if provider == "serpapi":
        return await serpapi_search(query, max_n)
    if provider == "mock":
        return await mock_search(query, max_n)
    raise RuntimeError(f"Unsupported SEARCH_PROVIDER: {settings.search_provider}")
