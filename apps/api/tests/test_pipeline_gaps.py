import pytest
from unittest.mock import patch, AsyncMock, MagicMock

from app.pipeline.compare import run_compare
from app.pipeline.online_lookup import lookup_with_mode
from app.schemas import LookupResponse, CompareResponse


@pytest.mark.asyncio
async def test_compare_handles_mode_exception():
    with patch("app.pipeline.compare.lookup_with_mode", side_effect=Exception("Boom")):
        result = await run_compare("Test Product", None, ["rule_based"])
        assert isinstance(result, CompareResponse)
        assert result.product_name == "Test Product"
        assert len(result.results) == 1
        assert result.results[0].status == "error"
        assert "Boom" in result.results[0].notes


@pytest.mark.asyncio
async def test_compare_multiple_modes_one_fails():
    call_count = 0
    async def side_effect(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            raise Exception("Fail")
        return LookupResponse(
            mode="rule_based", product_name="Test", query=None,
            barcode="123", confidence=0.9, candidates=[], status="matched",
            source="online_search", pipeline=[]
        )

    with patch("app.pipeline.compare.lookup_with_mode", side_effect=side_effect):
        result = await run_compare("Test", None, ["mode_a", "mode_b"])
        assert len(result.results) == 2
        assert result.results[0].status == "error"
        assert result.results[1].status == "matched"


@pytest.mark.asyncio
async def test_lookup_with_mode_unsupported_raises():
    with pytest.raises(RuntimeError, match="Unsupported mode"):
        await lookup_with_mode("Test", None, "nonexistent_mode")


@pytest.mark.asyncio
async def test_lookup_openrouter_web_search_no_key():
    with patch("app.llm.openrouter.settings") as s:
        s.openrouter_api_key = ""
        s.openrouter_base_url = "https://test"
        result = await lookup_with_mode("Test Product", None, "openrouter_web_search")
        assert result.status == "error"
        assert "OPENROUTER_API_KEY" in result.pipeline[0].detail


@pytest.mark.asyncio
async def test_lookup_qwen_web_search_no_key():
    with patch("app.llm.qwen.settings") as s:
        s.dashscope_api_key = ""
        s.qwen_responses_base_url = "https://test"
        result = await lookup_with_mode("Test Product", None, "qwen_web_search")
        assert result.status == "error"
        assert "DASHSCOPE_API_KEY" in result.pipeline[0].detail


@pytest.mark.asyncio
async def test_auto_lookup_erp_found_returns_directly():
    with patch("app.erp.client.settings") as s:
        s.erp_mode = "sql"
        s.erp_database_url = "postgresql://test"
        s.erp_sql_query = "SELECT *"

        mock_mappings = MagicMock()
        mock_mappings.all.return_value = [
            {"barcode": "8690504008699", "score": 0.95, "product_name": "Test"}
        ]

        mock_result = MagicMock()
        mock_result.mappings.return_value = mock_mappings

        mock_conn = MagicMock()
        mock_conn.execute = AsyncMock(return_value=mock_result)

        class ConnCtx:
            async def __aenter__(self):
                return mock_conn
            async def __aexit__(self, *args):
                pass

        mock_engine = MagicMock()
        mock_engine.connect.return_value = ConnCtx()
        mock_engine.dispose = AsyncMock()

        with patch("app.erp.client.create_async_engine", return_value=mock_engine):
            result = await lookup_with_mode("Test Product", None, "auto")
            assert result.source == "erp"
            assert result.status == "matched"


@pytest.mark.asyncio
async def test_lookup_judge_mode_with_matched_base_result_returns_early():
    with patch("app.pipeline.online_lookup.external_lookup", new_callable=AsyncMock) as mock_ext:
        mock_ext.return_value = LookupResponse(
            mode="deepseek_judge", product_name="Test", query="q",
            barcode="8690504008699", confidence=0.95, candidates=[],
            status="matched", source="online_search", pipeline=[]
        )
        result = await lookup_with_mode("Test", "q", "deepseek_judge")
        assert result.status == "matched"
        mock_ext.assert_called_once()


@pytest.mark.asyncio
async def test_lookup_judge_mode_with_no_candidates_returns_early():
    with patch("app.pipeline.online_lookup.external_lookup", new_callable=AsyncMock) as mock_ext:
        mock_ext.return_value = LookupResponse(
            mode="deepseek_judge", product_name="Test", query="q",
            barcode=None, confidence=0.0, candidates=[],
            status="not_found", source="online_search", pipeline=[]
        )
        result = await lookup_with_mode("Test", "q", "deepseek_judge")
        assert result.status == "not_found"


@pytest.mark.asyncio
async def test_lookup_qwen_judge_mode_with_matched_base_result_returns_early():
    with patch("app.pipeline.online_lookup.external_lookup", new_callable=AsyncMock) as mock_ext:
        mock_ext.return_value = LookupResponse(
            mode="qwen_judge", product_name="Test", query="q",
            barcode="8690504008699", confidence=0.95, candidates=[],
            status="matched", source="online_search", pipeline=[]
        )
        result = await lookup_with_mode("Test", "q", "qwen_judge")
        assert result.status == "matched"
        mock_ext.assert_called_once()


@pytest.mark.asyncio
async def test_lookup_qwen_judge_mode_with_no_candidates_returns_early():
    with patch("app.pipeline.online_lookup.external_lookup", new_callable=AsyncMock) as mock_ext:
        mock_ext.return_value = LookupResponse(
            mode="qwen_judge", product_name="Test", query="q",
            barcode=None, confidence=0.0, candidates=[],
            status="not_found", source="online_search", pipeline=[]
        )
        result = await lookup_with_mode("Test", "q", "qwen_judge")
        assert result.status == "not_found"


@pytest.mark.asyncio
async def test_lookup_qwen_judge_mode_no_key():
    with patch("app.llm.qwen_judge.settings") as s:
        s.dashscope_api_key = ""
        s.min_confidence = 0.85
        result = await lookup_with_mode("Test", "q", "qwen_judge")
        assert result.status in ("review", "not_found")


@pytest.mark.asyncio
async def test_lookup_openrouter_judge_mode_no_key():
    with patch("app.llm.openrouter.settings") as s:
        s.openrouter_api_key = ""
        s.min_confidence = 0.85
        result = await lookup_with_mode("Test", "q", "openrouter_judge")
        assert result.status in ("review", "not_found")
