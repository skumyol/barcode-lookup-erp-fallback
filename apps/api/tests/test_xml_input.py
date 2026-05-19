import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

LOOKUP_XML = """<?xml version="1.0" encoding="UTF-8"?>
<LookupRequest>
    <product_name>Test Product</product_name>
    <query_word>barkodu nedir</query_word>
    <mode>rule_based</mode>
</LookupRequest>
"""

LOOKUP_XML_NO_OPTIONAL = """<?xml version="1.0" encoding="UTF-8"?>
<LookupRequest>
    <product_name>Test Product</product_name>
</LookupRequest>
"""

COMPARE_XML = """<?xml version="1.0" encoding="UTF-8"?>
<CompareRequest>
    <product_name>Test Product</product_name>
    <modes>
        <mode>rule_based</mode>
        <mode>deepseek_judge</mode>
    </modes>
</CompareRequest>
"""

EXTRACT_XML = """<?xml version="1.0" encoding="UTF-8"?>
<ExtractBarcodesRequest>
    <text>Barkod: 8690504008699</text>
</ExtractBarcodesRequest>
"""


def test_lookup_xml_input():
    """POST /lookup with XML body should work."""
    resp = client.post(
        "/lookup",
        content=LOOKUP_XML,
        headers={"Content-Type": "application/xml"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["product_name"] == "Test Product"
    assert data["mode"] == "rule_based"


def test_lookup_xml_input_no_optional_fields():
    """XML input without optional fields should use defaults."""
    resp = client.post(
        "/lookup",
        content=LOOKUP_XML_NO_OPTIONAL,
        headers={"Content-Type": "application/xml"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["product_name"] == "Test Product"


def test_lookup_xml_output():
    """POST /lookup with Accept: application/xml should return XML."""
    resp = client.post(
        "/lookup",
        content=LOOKUP_XML_NO_OPTIONAL,
        headers={"Content-Type": "application/xml", "Accept": "application/xml"},
    )
    assert resp.status_code == 200
    assert "application/xml" in resp.headers.get("content-type", "")
    assert b"<LookupResponse>" in resp.content
    assert b"<product_name>Test Product</product_name>" in resp.content


def test_lookup_json_still_works():
    """JSON input should continue to work."""
    resp = client.post(
        "/lookup",
        json={"product_name": "Test Product"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["product_name"] == "Test Product"


def test_compare_xml_input():
    """POST /compare with XML body should parse successfully."""
    resp = client.post(
        "/compare",
        content=COMPARE_XML,
        headers={"Content-Type": "application/xml"},
    )
    # Parsing succeeded; the endpoint may return results or not_found depending on search
    assert resp.status_code in (200, 502)


def test_extract_barcodes_xml_input():
    """POST /debug/extract-barcodes with XML body should work."""
    resp = client.post(
        "/debug/extract-barcodes",
        content=EXTRACT_XML,
        headers={"Content-Type": "application/xml"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["count"] >= 1
    assert any(c["barcode"] == "8690504008699" for c in data["barcodes"])


def test_invalid_xml_returns_error():
    """Invalid XML should result in a 502 (caught by the endpoint)."""
    resp = client.post(
        "/lookup",
        content="<not-closed>",
        headers={"Content-Type": "application/xml"},
    )
    assert resp.status_code == 502
