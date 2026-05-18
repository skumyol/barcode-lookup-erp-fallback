import pytest
from app.pipeline.online_lookup import candidates_from_results, lookup_with_mode


@pytest.mark.asyncio
async def test_rule_based_pipeline_returns_candidate():
    from unittest.mock import patch
    with patch("app.pipeline.online_lookup.search_web") as mock_search:
        mock_search.return_value = [
            {"title": "Test Product", "url": "https://example.com", "snippet": "Barkod: 8690504008699"}
        ]
        result = await lookup_with_mode("DORE SADE KRE.DOL.ÇİK.BİSK.86Gx24", "barkodu nedir", "rule_based")
    assert result.source == "online_search"
    assert result.mode == "rule_based"
    assert len(result.candidates) > 0
    assert result.candidates[0].barcode is not None
    assert result.candidates[0].barcode_type is not None
    assert result.candidates[0].score_breakdown is not None
    assert len(result.pipeline) > 0


@pytest.mark.asyncio
async def test_lookup_rule_based_no_candidates():
    # Mock search returns fixed results, so we test that the pipeline handles
    # cases where candidates score below threshold as "review" (not "matched")
    result = await lookup_with_mode("XYZZYTHUD_FOOBAR_1234567890", "barkodu nedir", "rule_based")
    assert result.status in ("not_found", "review")
    assert result.mode == "rule_based"
    assert result.source == "online_search"


@pytest.mark.asyncio
async def test_auto_mode_works():
    result = await lookup_with_mode("DORE SADE KRE.DOL.ÇİK.BİSK.86Gx24", "barkodu nedir", "auto")
    assert result.source in ("online_search", "erp")
    assert result.mode == "auto"


def test_candidates_from_results_extracts_and_scores():
    results = [
        {"title": "Test Product", "url": "https://example.com", "snippet": "Barkod: 8690504008699"},
    ]
    candidates = candidates_from_results("Test Product", results)
    assert len(candidates) == 1
    assert candidates[0].barcode == "8690504008699"
    assert candidates[0].barcode_type == "EAN13"
    assert candidates[0].valid_checksum is True
    assert candidates[0].score_breakdown is not None


def test_candidates_from_results_empty():
    candidates = candidates_from_results("Nothing", [])
    assert candidates == []


def test_candidates_from_results_deduplicates():
    results = [
        {"title": "T1", "snippet": "Barkod: 8690504008699", "url": "http://a.com"},
        {"title": "T2", "snippet": "Barkod: 8690504008699", "url": "http://b.com"},
    ]
    candidates = candidates_from_results("Test", results)
    assert len(candidates) == 1
    assert candidates[0].barcode == "8690504008699"
