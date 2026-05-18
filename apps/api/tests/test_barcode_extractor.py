import pytest
from app.barcode.scorer import extract_barcodes


def test_extract_barcodes_ean13():
    assert "8690504008699" in extract_barcodes("Barkod: 8690504008699")


def test_extract_barcodes_mixed_text():
    codes = extract_barcodes("Product 8690504008699 is available at stores. UPC 123456789012 also works.")
    assert "8690504008699" in codes
    assert "123456789012" in codes


def test_extract_barcodes_empty():
    assert extract_barcodes("") == []


def test_extract_barcodes_no_match():
    assert extract_barcodes("No barcode here, just some text and numbers 12345.") == []


def test_extract_barcodes_deduplicates():
    codes = extract_barcodes("8690504008699 and again 8690504008699")
    assert codes.count("8690504008699") == 1


def test_extract_barcodes_ean8():
    assert "12345670" in extract_barcodes("EAN-8: 12345670")


def test_extract_barcodes_gtin14():
    assert "12345678901234" in extract_barcodes("GTIN-14: 12345678901234")


def test_extract_barcodes_ignores_embedded_in_larger_numbers():
    codes = extract_barcodes("123456789012345")  # 15 digits
    assert codes == []
