from app.config import settings
from app.schemas import SearchResult


def build_query(product_name: str, query_word: str | None = None) -> str:
    return f"{product_name.strip()} {(query_word or settings.query_word).strip()}".strip()


def build_queries(product_name: str, query_word: str | None = None) -> list[str]:
    qw = (query_word or settings.query_word).strip()
    return [
        f"{product_name} {qw} Türkiye",
        f"{product_name} barkod Türkiye",
        f"{product_name} ean Türkiye",
        f"{product_name} gtin Türkiye",
        f"{product_name} ürün barkodu market toptan perakende Türkiye",
    ]


def normalize_search_results(results: list[dict], provider: str) -> list[SearchResult]:
    return [
        SearchResult(
            rank=i,
            title=r.get("title"),
            url=r.get("link") or r.get("url"),
            snippet=r.get("snippet"),
            provider=provider,
        )
        for i, r in enumerate(results)
    ]
