import pytest
from app.search.query_builder import build_query, build_queries


def test_build_query_uses_default_word():
    q = build_query("Test Product")
    assert q == "Test Product barkodu nedir"


def test_build_query_custom_word():
    q = build_query("Test Product", "ürün barkodu")
    assert q == "Test Product ürün barkodu"


def test_build_queries_returns_5_variants():
    queries = build_queries("Test Product", "barkodu nedir")
    assert len(queries) == 5


def test_build_queries_all_contain_product():
    queries = build_queries("Test Product", "barkodu nedir")
    for q in queries:
        assert "Test Product" in q


def test_build_queries_variants():
    queries = build_queries("PROD", "barkodu nedir")
    assert "PROD barkodu nedir Türkiye" in queries
    assert "PROD barkod Türkiye" in queries
    assert "PROD ean Türkiye" in queries
    assert "PROD gtin Türkiye" in queries
    assert "PROD ürün barkodu market toptan perakende Türkiye" in queries


def test_build_query_strips_whitespace():
    q = build_query("  Test  Product  ", "  barkodu  ")
    assert q == "Test  Product barkodu"
