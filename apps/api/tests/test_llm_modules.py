import pytest
from unittest.mock import patch, AsyncMock, MagicMock

from app.llm.deepseek import deepseek_judge
from app.llm.openrouter import openrouter_judge, openrouter_web_search
from app.llm.qwen import qwen_web_search
from app.llm.qwen_judge import qwen_judge
from app.llm.router import judge_candidates
from app.schemas import BarcodeCandidate, PipelineEvent


# ── httpx mock helpers ──
class MockResponse:
    def __init__(self, json_data):
        self._json = json_data

    def json(self):
        return self._json

    def raise_for_status(self):
        pass


class MockClient:
    def __init__(self, response):
        self._response = response

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass

    async def post(self, *args, **kwargs):
        return self._response


# ── DeepSeek tests ──

@pytest.mark.asyncio
async def test_deepseek_judge_skipped_without_key():
    with patch("app.llm.deepseek.settings") as s:
        s.openrouter_api_key = ""
        result = await deepseek_judge("Prod", "q", [], [], [])
        assert "OpenRouter API key not configured" in result.notes
        assert result.status == "not_found"


@pytest.mark.asyncio
async def test_deepseek_judge_success_with_valid_barcode():
    with patch("app.llm.deepseek.settings") as s:
        s.openrouter_api_key = "test-key"
        s.openrouter_base_url = "https://api.test"
        s.openrouter_deepseek_judge_model = "test-model"
        s.min_confidence = 0.85

        data = {
            "choices": [{"message": {"content": '{"barcode":"8690504008699","confidence":0.95,"status":"matched","reason":"ok"}'}}]
        }

        with patch("httpx.AsyncClient", return_value=MockClient(MockResponse(data))):
            candidates = [BarcodeCandidate(barcode="8690504008699", score=0.9)]
            result = await deepseek_judge("Prod", "q", candidates, [], [])
            assert result.barcode == "8690504008699"
            assert result.confidence == 0.95
            assert result.status == "matched"


@pytest.mark.asyncio
async def test_deepseek_judge_rejects_invented_barcode():
    with patch("app.llm.deepseek.settings") as s:
        s.openrouter_api_key = "test-key"
        s.openrouter_base_url = "https://api.test"
        s.openrouter_deepseek_judge_model = "test-model"
        s.min_confidence = 0.85

        data = {
            "choices": [{"message": {"content": '{"barcode":"9999999999999","confidence":0.95,"status":"matched"}'}}]
        }

        with patch("httpx.AsyncClient", return_value=MockClient(MockResponse(data))):
            candidates = [BarcodeCandidate(barcode="8690504008699", score=0.9)]
            result = await deepseek_judge("Prod", "q", candidates, [], [])
            assert result.barcode is None
            assert result.status == "review"


@pytest.mark.asyncio
async def test_deepseek_judge_api_error():
    with patch("app.llm.deepseek.settings") as s:
        s.openrouter_api_key = "test-key"
        s.openrouter_base_url = "https://api.test"
        s.openrouter_deepseek_judge_model = "test-model"
        s.min_confidence = 0.85

        class FailingClient:
            async def __aenter__(self):
                raise Exception("Timeout")
            async def __aexit__(self, *args):
                pass

        with patch("httpx.AsyncClient", return_value=FailingClient()):
            candidates = [BarcodeCandidate(barcode="8690504008699", score=0.9)]
            result = await deepseek_judge("Prod", "q", candidates, [], [])
            assert "OpenRouter (DeepSeek) API error" in result.notes


# ── OpenRouter tests ──

@pytest.mark.asyncio
async def test_openrouter_judge_skipped_without_key():
    with patch("app.llm.openrouter.settings") as s:
        s.openrouter_api_key = ""
        result = await openrouter_judge("Prod", "q", [], [], [])
        assert "OpenRouter API key not configured" in result.notes


@pytest.mark.asyncio
async def test_openrouter_judge_success():
    with patch("app.llm.openrouter.settings") as s:
        s.openrouter_api_key = "test-key"
        s.openrouter_base_url = "https://api.test"
        s.openrouter_judge_model = "test-model"
        s.min_confidence = 0.85

        data = {
            "choices": [{"message": {"content": '{"barcode":"8690504008699","confidence":0.95,"status":"matched","reason":"ok"}'}}]
        }

        with patch("httpx.AsyncClient", return_value=MockClient(MockResponse(data))):
            candidates = [BarcodeCandidate(barcode="8690504008699", score=0.9)]
            result = await openrouter_judge("Prod", "q", candidates, [], [])
            assert result.barcode == "8690504008699"


@pytest.mark.asyncio
async def test_openrouter_web_search_no_key():
    with patch("app.llm.openrouter.settings") as s:
        s.openrouter_api_key = ""
        s.openrouter_base_url = "https://test"
        result = await openrouter_web_search("Prod", "q")
        assert result.status == "error"
        assert "OPENROUTER_API_KEY" in result.pipeline[0].detail


@pytest.mark.asyncio
async def test_openrouter_web_search_success():
    with patch("app.llm.openrouter.settings") as s:
        s.openrouter_api_key = "test-key"
        s.openrouter_base_url = "https://api.test"
        s.openrouter_search_model = "search-model"
        s.min_confidence = 0.85

        data = {
            "choices": [{"message": {"content": '{"barcode":"8690504008699","source_title":"Test","barcode_type":"EAN13","confidence":0.95}'}}]
        }

        with patch("httpx.AsyncClient", return_value=MockClient(MockResponse(data))):
            result = await openrouter_web_search("Prod", "q")
            assert result.barcode == "8690504008699"
            assert result.confidence > 0
            assert len(result.candidates) > 0
            assert result.candidates[0].barcode_type == "EAN13"


@pytest.mark.asyncio
async def test_openrouter_judge_api_error():
    with patch("app.llm.openrouter.settings") as s:
        s.openrouter_api_key = "test-key"
        s.openrouter_base_url = "https://api.test"
        s.openrouter_judge_model = "test-model"
        s.min_confidence = 0.85

        class FailingClient:
            async def __aenter__(self):
                raise Exception("Connection refused")
            async def __aexit__(self, *args):
                pass

        with patch("httpx.AsyncClient", return_value=FailingClient()):
            candidates = [BarcodeCandidate(barcode="8690504008699", score=0.9)]
            result = await openrouter_judge("Prod", "q", candidates, [], [])
            assert "OpenRouter API error" in result.notes


@pytest.mark.asyncio
async def test_openrouter_judge_rejects_invented_barcode():
    with patch("app.llm.openrouter.settings") as s:
        s.openrouter_api_key = "test-key"
        s.openrouter_base_url = "https://api.test"
        s.openrouter_judge_model = "test-model"
        s.min_confidence = 0.85

        data = {
            "choices": [{"message": {"content": '{"barcode":"9999999999999","confidence":0.95,"status":"matched"}'}}]
        }

        with patch("httpx.AsyncClient", return_value=MockClient(MockResponse(data))):
            candidates = [BarcodeCandidate(barcode="8690504008699", score=0.9)]
            result = await openrouter_judge("Prod", "q", candidates, [], [])
            assert result.barcode is None
            assert result.status == "review"


@pytest.mark.asyncio
async def test_openrouter_web_search_api_error():
    with patch("app.llm.openrouter.settings") as s:
        s.openrouter_api_key = "test-key"
        s.openrouter_base_url = "https://api.test"
        s.openrouter_search_model = "search-model"

        class FailingClient:
            async def __aenter__(self):
                raise Exception("Timeout")
            async def __aexit__(self, *args):
                pass

        with patch("httpx.AsyncClient", return_value=FailingClient()):
            result = await openrouter_web_search("Prod", "q")
            assert result.status == "error"
            assert "OpenRouter web search error" in result.notes


@pytest.mark.asyncio
async def test_qwen_web_search_api_error():
    with patch("app.llm.qwen.settings") as s:
        s.openrouter_api_key = "test-key"
        s.openrouter_qwen_search_model = "qwen-test"
        s.openrouter_base_url = "https://api.test"

        class FailingClient:
            async def __aenter__(self):
                raise Exception("Network error")
            async def __aexit__(self, *args):
                pass

        with patch("httpx.AsyncClient", return_value=FailingClient()):
            result = await qwen_web_search("Prod", "q")
            assert result.status == "error"
            assert "OpenRouter (Qwen) web search error" in result.notes


@pytest.mark.asyncio
async def test_openrouter_web_search_no_barcode_in_response():
    with patch("app.llm.openrouter.settings") as s:
        s.openrouter_api_key = "test-key"
        s.openrouter_base_url = "https://api.test"
        s.openrouter_search_model = "search-model"
        s.min_confidence = 0.85

        data = {
            "choices": [{"message": {"content": '{"barcode":null}'}}]
        }

        with patch("httpx.AsyncClient", return_value=MockClient(MockResponse(data))):
            result = await openrouter_web_search("Prod", "q")
            assert result.barcode is None
            assert result.candidates == []


# ── Qwen tests ──

@pytest.mark.asyncio
async def test_qwen_web_search_no_key():
    with patch("app.llm.qwen.settings") as s:
        s.openrouter_api_key = ""
        s.openrouter_base_url = "https://test"
        result = await qwen_web_search("Prod", "q")
        assert result.status == "error"
        assert "OPENROUTER_API_KEY" in result.pipeline[0].detail


@pytest.mark.asyncio
async def test_qwen_web_search_success():
    with patch("app.llm.qwen.settings") as s:
        s.openrouter_api_key = "test-key"
        s.openrouter_qwen_search_model = "qwen-test"
        s.openrouter_base_url = "https://api.test"
        s.min_confidence = 0.85

        data = {
            "choices": [{"message": {"content": '{"barcode":"8690504008699","source_title":"Test","barcode_type":"EAN13","confidence":0.95}'}}]
        }

        with patch("httpx.AsyncClient", return_value=MockClient(MockResponse(data))):
            result = await qwen_web_search("Prod", "q")
            assert result.barcode == "8690504008699"
            assert len(result.candidates) > 0


@pytest.mark.asyncio
async def test_qwen_web_search_empty_output():
    with patch("app.llm.qwen.settings") as s:
        s.openrouter_api_key = "test-key"
        s.openrouter_qwen_search_model = "qwen-test"
        s.openrouter_base_url = "https://api.test"
        s.min_confidence = 0.85

        data = {"choices": [{"message": {"content": ""}}]}

        with patch("httpx.AsyncClient", return_value=MockClient(MockResponse(data))):
            result = await qwen_web_search("Prod", "q")
            assert result.barcode is None
            assert result.candidates == []


# ── Qwen Judge tests ──

@pytest.mark.asyncio
async def test_qwen_judge_skipped_without_key():
    with patch("app.llm.qwen_judge.settings") as s:
        s.openrouter_api_key = ""
        result = await qwen_judge("Prod", "q", [], [], [])
        assert "OpenRouter API key not configured" in result.notes
        assert result.status == "not_found"


@pytest.mark.asyncio
async def test_qwen_judge_success_with_valid_barcode():
    with patch("app.llm.qwen_judge.settings") as s:
        s.openrouter_api_key = "test-key"
        s.openrouter_base_url = "https://api.test"
        s.openrouter_qwen_judge_model = "qwen-test"
        s.min_confidence = 0.85

        data = {
            "choices": [{"message": {"content": '{"barcode":"8690504008699","confidence":0.95,"status":"matched","reason":"ok"}'}}]
        }

        with patch("httpx.AsyncClient", return_value=MockClient(MockResponse(data))):
            candidates = [BarcodeCandidate(barcode="8690504008699", score=0.9)]
            result = await qwen_judge("Prod", "q", candidates, [], [])
            assert result.barcode == "8690504008699"
            assert result.confidence == 0.95
            assert result.status == "matched"


@pytest.mark.asyncio
async def test_qwen_judge_rejects_invented_barcode():
    with patch("app.llm.qwen_judge.settings") as s:
        s.openrouter_api_key = "test-key"
        s.openrouter_base_url = "https://api.test"
        s.openrouter_qwen_judge_model = "qwen-test"
        s.min_confidence = 0.85

        data = {
            "choices": [{"message": {"content": '{"barcode":"9999999999999","confidence":0.95,"status":"matched"}'}}]
        }

        with patch("httpx.AsyncClient", return_value=MockClient(MockResponse(data))):
            candidates = [BarcodeCandidate(barcode="8690504008699", score=0.9)]
            result = await qwen_judge("Prod", "q", candidates, [], [])
            assert result.barcode is None
            assert result.status == "review"


@pytest.mark.asyncio
async def test_qwen_judge_api_error():
    with patch("app.llm.qwen_judge.settings") as s:
        s.openrouter_api_key = "test-key"
        s.openrouter_base_url = "https://api.test"
        s.openrouter_qwen_judge_model = "qwen-test"
        s.min_confidence = 0.85

        class FailingClient:
            async def __aenter__(self):
                raise Exception("Timeout")
            async def __aexit__(self, *args):
                pass

        with patch("httpx.AsyncClient", return_value=FailingClient()):
            candidates = [BarcodeCandidate(barcode="8690504008699", score=0.9)]
            result = await qwen_judge("Prod", "q", candidates, [], [])
            assert "OpenRouter (Qwen) API error" in result.notes


# ── Router tests ──

@pytest.mark.asyncio
async def test_judge_candidates_deepseek():
    with patch("app.llm.deepseek.deepseek_judge", new_callable=AsyncMock) as mock:
        mock.return_value = MagicMock(mode="deepseek_judge")
        result = await judge_candidates("deepseek_judge", "Prod", "q", [], [], [])
        mock.assert_called_once_with("Prod", "q", [], [], [])
        assert result.mode == "deepseek_judge"


@pytest.mark.asyncio
async def test_judge_candidates_openrouter():
    with patch("app.llm.openrouter.openrouter_judge", new_callable=AsyncMock) as mock:
        mock.return_value = MagicMock(mode="openrouter_judge")
        result = await judge_candidates("openrouter_judge", "Prod", "q", [], [], [])
        mock.assert_called_once_with("Prod", "q", [], [], [])
        assert result.mode == "openrouter_judge"


@pytest.mark.asyncio
async def test_judge_candidates_qwen():
    with patch("app.llm.qwen_judge.qwen_judge", new_callable=AsyncMock) as mock:
        mock.return_value = MagicMock(mode="qwen_judge")
        result = await judge_candidates("qwen_judge", "Prod", "q", [], [], [])
        mock.assert_called_once_with("Prod", "q", [], [], [])
        assert result.mode == "qwen_judge"


@pytest.mark.asyncio
async def test_judge_candidates_unknown_mode():
    with pytest.raises(ValueError, match="Unknown judge mode"):
        await judge_candidates("unknown", "Prod", "q", [], [], [])
