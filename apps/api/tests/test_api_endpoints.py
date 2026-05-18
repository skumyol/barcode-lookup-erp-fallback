import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch

from app.main import app

client = TestClient(app)


def test_health_endpoint():
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    assert "version" in data
    assert "default_mode" in data
    assert data["default_mode"] == "openrouter_web_search"


def test_modes_endpoint():
    resp = client.get("/modes")
    assert resp.status_code == 200
    data = resp.json()
    modes = data["modes"]
    assert len(modes) == 4
    mode_ids = {m["id"] for m in modes}
    assert mode_ids == {"rule_based", "deepseek_judge", "openrouter_web_search", "qwen_web_search"}
    for m in modes:
        assert "uses_search" in m
        assert "uses_llm" in m


def test_lookup_endpoint_rule_based():
    with patch("app.pipeline.online_lookup.search_web") as mock_search:
        mock_search.return_value = [
            {"title": "Test Product", "url": "https://example.com", "snippet": "Barkod: 8690504008699"}
        ]
        resp = client.post("/lookup", json={"product_name": "DORE SADE KRE.DOL.ÇİK.BİSK.86Gx24", "mode": "rule_based"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["mode"] == "rule_based"
    assert data["source"] == "online_search"
    assert len(data["pipeline"]) > 0
    assert data["candidates"][0]["barcode_type"] is not None
    assert data["candidates"][0]["score_breakdown"] is not None


def test_lookup_endpoint_defaults_to_configured_mode():
    with patch("app.api.routes_lookup.lookup_with_mode") as mock_lookup:
        mock_lookup.return_value = {
            "mode": "openrouter_web_search",
            "product_name": "Test Product",
            "query": None,
            "barcode": None,
            "confidence": 0.0,
            "candidates": [],
            "status": "not_found",
            "source": "online_search",
            "pipeline": [],
            "notes": None,
            "raw_model_output": None,
        }
        resp = client.post("/lookup", json={"product_name": "Test Product"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["mode"] == "openrouter_web_search"
        mock_lookup.assert_called_once()


def test_lookup_endpoint_invalid_empty_name():
    resp = client.post("/lookup", json={"product_name": "A"})
    assert resp.status_code == 422  # Pydantic validation error


def test_debug_extract_barcodes():
    resp = client.post("/debug/extract-barcodes", json={"text": "Barkod: 8690504008699"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["count"] == 1
    assert data["barcodes"][0]["barcode"] == "8690504008699"
    assert data["barcodes"][0]["type"] == "EAN13"


def test_debug_extract_barcodes_empty():
    resp = client.post("/debug/extract-barcodes", json={"text": ""})
    assert resp.status_code == 200
    data = resp.json()
    assert data["count"] == 0


def test_debug_score_candidates():
    resp = client.post(
        "/debug/score-candidates",
        json={
            "product_name": "Test Product",
            "search_results": [
                {"title": "Test Title", "snippet": "Barkod: 8690504008699", "url": "http://example.com"}
            ],
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["count"] >= 1
    c = data["candidates"][0]
    assert c["barcode"] == "8690504008699"
    assert c["barcode_type"] == "EAN13"
    assert c["valid_checksum"] is True
    assert "score_breakdown" in c


def test_debug_score_candidates_no_barcode():
    resp = client.post(
        "/debug/score-candidates",
        json={
            "product_name": "Test Product",
            "search_results": [
                {"title": "No Barcode Here", "snippet": "Just some text", "url": "http://example.com"}
            ],
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["count"] == 0


def test_search_test_endpoint():
    resp = client.post("/search/test", json={"query": "test", "provider": "mock", "max_results": 5})
    assert resp.status_code == 200
    data = resp.json()
    assert data["provider"] == "mock"
    assert data["count"] == 0
    assert "results" in data


def test_search_test_unknown_provider():
    resp = client.post("/search/test", json={"query": "test", "provider": "nonexistent"})
    assert resp.status_code == 400


def test_compare_endpoint():
    resp = client.post("/compare", json={"product_name": "Test Product", "modes": ["rule_based"]})
    assert resp.status_code == 200
    data = resp.json()
    assert data["product_name"] == "Test Product"
    assert len(data["results"]) == 1
    assert data["results"][0]["mode"] == "rule_based"
