import pytest
from app.barcode.scorer import score_candidate


def test_score_candidate_returns_tuple():
    result = score_candidate("8690504008699", "Test Product", "Test Product Title", "Barkod: 8690504008699", 0)
    assert isinstance(result, tuple)
    assert len(result) == 2
    score, breakdown = result
    assert isinstance(score, float)
    assert isinstance(breakdown, dict)


def test_score_candidate_breakdown_keys():
    _, breakdown = score_candidate("8690504008699", "Test Product", "Test Title", "Barkod: 8690504008699", 0)
    expected_keys = {"name_similarity", "barcode_validity", "result_rank", "barkod_keyword_presence", "size_pack_match", "source_quality", "occurrence_count"}
    assert set(breakdown.keys()) == expected_keys


def test_score_candidate_perfect_match():
    score, breakdown = score_candidate("8690504008699", "Test Product", "Test Product", "Barkod: 8690504008699", 0, barcode_type="EAN13", valid_checksum=True)
    assert score > 0.5
    assert breakdown["barcode_validity"] == 1.0
    assert breakdown["barkod_keyword_presence"] == 1.0


def test_score_candidate_no_similarity():
    score, _ = score_candidate("8690504008699", "Product A", "Completely Different Item", "No barcode keyword here", 0)
    assert score < 0.6


def test_score_candidate_rank_decay():
    score_rank0, _ = score_candidate("8690504008699", "Test", "Test snippet", "barkod: 8690504008699", 0)
    score_rank9, _ = score_candidate("8690504008699", "Test", "Test snippet", "barkod: 8690504008699", 9)
    assert score_rank0 > score_rank9


def test_score_candidate_invalid_checksum():
    score_valid, _ = score_candidate("8690504008699", "Test", "Test", "Test", 0, barcode_type="EAN13", valid_checksum=True)
    score_invalid, _ = score_candidate("1234567890123", "Test", "Test", "Test", 0, barcode_type="EAN13", valid_checksum=False)
    assert score_valid > score_invalid


def test_score_capped_at_one():
    score, _ = score_candidate("8690504008699", "", "", "", 0)
    assert 0 <= score <= 1.0
