import pytest
from app.barcode.scorer import classify_barcode, is_valid_ean13


def test_classify_barcode_ean8():
    assert classify_barcode("12345670") == "EAN8"


def test_classify_barcode_upc_a():
    assert classify_barcode("123456789012") == "UPC_A"


def test_classify_barcode_ean13():
    assert classify_barcode("1234567890123") == "EAN13"


def test_classify_barcode_gtin14():
    assert classify_barcode("12345678901234") == "GTIN14"


def test_classify_barcode_unknown():
    assert classify_barcode("12345") is None
    assert classify_barcode("123456789") is None


def test_is_valid_ean13_valid():
    assert is_valid_ean13("8690504008699") is True


def test_is_valid_ean13_invalid_checksum():
    assert is_valid_ean13("8690504008690") is False


def test_is_valid_ean13_wrong_length():
    assert is_valid_ean13("86905040086") is False
    assert is_valid_ean13("86905040086991") is False


def test_is_valid_ean13_non_digit():
    assert is_valid_ean13("869050400869X") is False
