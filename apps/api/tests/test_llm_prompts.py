import json

import pytest

from app.llm.prompts import build_judge_prompt, parse_model_json, response_from_candidates
from app.schemas import BarcodeCandidate, PipelineEvent


def test_build_judge_prompt_returns_valid_json():
    candidates = [BarcodeCandidate(barcode="8690504008699", score=0.95)]
    results = [{"title": "Test"}]
    prompt = build_judge_prompt("Product", "query", candidates, results)
    data = json.loads(prompt)
    assert data["product_name"] == "Product"
    assert data["query"] == "query"
    assert len(data["candidate_barcodes"]) == 1
    assert data["candidate_barcodes"][0]["barcode"] == "8690504008699"
    assert data["output_schema"]["barcode"] == "string or null"


def test_parse_model_json_plain_object():
    assert parse_model_json('{"barcode":"123"}') == {"barcode": "123"}


def test_parse_model_json_with_json_code_block():
    text = '```json\n{"barcode":"123"}\n```'
    assert parse_model_json(text) == {"barcode": "123"}


def test_parse_model_json_with_plain_code_block():
    text = '```\n{"barcode":"123"}\n```'
    assert parse_model_json(text) == {"barcode": "123"}


def test_parse_model_json_with_extra_text():
    text = 'Some text before {\"barcode\":\"123\"} and after'
    assert parse_model_json(text) == {"barcode": "123"}


def test_response_from_candidates_matched():
    candidates = [BarcodeCandidate(barcode="8690504008699", score=0.95)]
    pipeline = [PipelineEvent(stage="test", status="ok")]
    resp = response_from_candidates("rule_based", "Prod", "q", candidates, 0.85, "online", pipeline)
    assert resp.status == "matched"
    assert resp.barcode == "8690504008699"
    assert resp.confidence == 0.95
    assert resp.mode == "rule_based"
    assert resp.source == "online"


def test_response_from_candidates_review():
    candidates = [BarcodeCandidate(barcode="8690504008699", score=0.5)]
    resp = response_from_candidates("rule_based", "Prod", "q", candidates, 0.85, "online", [])
    assert resp.status == "review"
    assert resp.barcode == "8690504008699"
    assert resp.confidence == 0.5


def test_response_from_candidates_not_found():
    resp = response_from_candidates("rule_based", "Prod", "q", [], 0.85, "online", [])
    assert resp.status == "not_found"
    assert resp.barcode is None
    assert resp.confidence == 0.0


def test_response_from_candidates_with_notes_and_raw():
    candidates = [BarcodeCandidate(barcode="8690504008699", score=0.95)]
    resp = response_from_candidates(
        "mode", "Prod", "q", candidates, 0.85, "src", [],
        notes="note", raw_model_output={"key": "val"}
    )
    assert resp.notes == "note"
    assert resp.raw_model_output == {"key": "val"}
