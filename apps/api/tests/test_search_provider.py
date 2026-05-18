import pytest
from unittest.mock import patch

from app.search.provider_router import (
    mock_search,
    search_web,
    serper_search,
    google_cse_search,
    serpapi_search,
)


@pytest.mark.asyncio
async def test_mock_search_returns_dynamic_result():
    results = await mock_search("test", 5)
    assert len(results) == 1
    assert "test" in results[0]["title"]
    assert "Arama Sonucu" in results[0]["title"]
    assert "Barkod:" in results[0]["snippet"]


@pytest.mark.asyncio
async def test_mock_search_respects_max_results():
    results = await mock_search("test", 0)
    assert results == []


@pytest.mark.asyncio
async def test_search_web_with_mock_provider():
    with patch("app.search.provider_router.settings") as s:
        s.search_provider = "mock"
        s.max_results = 10
        results = await search_web("test query")
        assert len(results) >= 1
        assert "test query" in results[0]["title"]
        assert "Arama Sonucu" in results[0]["title"]


@pytest.mark.asyncio
async def test_search_web_unsupported_provider_raises():
    with patch("app.search.provider_router.settings") as s:
        s.search_provider = "unknown_provider"
        with pytest.raises(RuntimeError, match="Unsupported SEARCH_PROVIDER"):
            await search_web("test")


@pytest.mark.asyncio
async def test_serper_search_missing_key_raises():
    with patch("app.search.provider_router.settings") as s:
        s.serper_api_key = ""
        with pytest.raises(RuntimeError, match="SERPER_API_KEY"):
            await serper_search("test", 5)


@pytest.mark.asyncio
async def test_google_cse_search_missing_key_raises():
    with patch("app.search.provider_router.settings") as s:
        s.google_cse_api_key = ""
        s.google_cse_id = "some-id"
        with pytest.raises(RuntimeError, match="GOOGLE_CSE_API_KEY"):
            await google_cse_search("test", 5)


@pytest.mark.asyncio
async def test_google_cse_search_missing_id_raises():
    with patch("app.search.provider_router.settings") as s:
        s.google_cse_api_key = "key"
        s.google_cse_id = ""
        with pytest.raises(RuntimeError, match="GOOGLE_CSE"):
            await google_cse_search("test", 5)


@pytest.mark.asyncio
async def test_serpapi_search_missing_key_raises():
    with patch("app.search.provider_router.settings") as s:
        s.serpapi_api_key = ""
        with pytest.raises(RuntimeError, match="SERPAPI_API_KEY"):
            await serpapi_search("test", 5)
