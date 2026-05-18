import pytest
from app.barcode.scorer import normalize_product_name


def test_normalize_turkish_chars():
    result = normalize_product_name("İĞÜŞÖÇ")
    assert result == "IGUSOC"


def test_normalize_punctuation():
    result = normalize_product_name("DORE.SADE-KRE_DOL")
    assert result == "DORE SADE KRE DOL"


def test_normalize_whitespace():
    result = normalize_product_name("  Multiple   Spaces  ")
    assert result == "MULTIPLE SPACES"


def test_normalize_lowercase():
    result = normalize_product_name("lowercase product")
    assert result == "LOWERCASE PRODUCT"


def test_normalize_product_name_typical():
    result = normalize_product_name("DORE SADE KRE.DOL.ÇİK.BİSK.86Gx24")
    assert "DORE" in result
    assert "CIK" in result
    assert "BISK" in result
