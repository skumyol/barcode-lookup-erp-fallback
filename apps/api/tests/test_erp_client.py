import pytest
from unittest.mock import patch, AsyncMock, MagicMock

from app.erp.client import query_erp_product


@pytest.mark.asyncio
async def test_erp_mock_mode_returns_not_found():
    with patch("app.erp.client.settings") as s:
        s.erp_mode = "mock"
        candidates, events = await query_erp_product("ANY PRODUCT")
        assert candidates == []
        assert events[0].status == "not_found"
        assert "mock is enabled" in events[0].detail


@pytest.mark.asyncio
async def test_erp_sql_mode_missing_database_url():
    with patch("app.erp.client.settings") as s:
        s.erp_mode = "sql"
        s.erp_database_url = ""
        s.erp_sql_query = "SELECT *"
        candidates, events = await query_erp_product("ANY")
        assert events[0].status == "error"
        assert "ERP_DATABASE_URL" in events[0].detail


@pytest.mark.asyncio
async def test_erp_sql_mode_missing_sql_query():
    with patch("app.erp.client.settings") as s:
        s.erp_mode = "sql"
        s.erp_database_url = "postgresql://test"
        s.erp_sql_query = ""
        candidates, events = await query_erp_product("ANY")
        assert events[0].status == "error"
        assert "ERP_SQL_QUERY" in events[0].detail


@pytest.mark.asyncio
async def test_erp_sql_mode_success():
    with patch("app.erp.client.settings") as s:
        s.erp_mode = "sql"
        s.erp_database_url = "postgresql://test"
        s.erp_sql_query = "SELECT * FROM products"

        mock_mappings = MagicMock()
        mock_mappings.all.return_value = [
            {"barcode": "8690504008699", "score": 0.95, "product_name": "Test Product"}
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
            candidates, events = await query_erp_product("Test Product")
            assert len(candidates) == 1
            assert candidates[0].barcode == "8690504008699"
            assert candidates[0].score == 0.95
            assert candidates[0].source == "erp_sql"
            assert events[0].status == "found"
            assert "1 candidate" in events[0].detail


@pytest.mark.asyncio
async def test_erp_sql_mode_no_rows():
    with patch("app.erp.client.settings") as s:
        s.erp_mode = "sql"
        s.erp_database_url = "postgresql://test"
        s.erp_sql_query = "SELECT *"

        mock_mappings = MagicMock()
        mock_mappings.all.return_value = []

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
            candidates, events = await query_erp_product("Missing")
            assert candidates == []
            assert events[0].status == "not_found"


@pytest.mark.asyncio
async def test_erp_sql_mode_skips_row_without_barcode():
    with patch("app.erp.client.settings") as s:
        s.erp_mode = "sql"
        s.erp_database_url = "postgresql://test"
        s.erp_sql_query = "SELECT *"

        mock_mappings = MagicMock()
        mock_mappings.all.return_value = [
            {"barcode": None, "product_name": "No Barcode"},
            {"barcode": "8690504008699", "score": 0.9, "product_name": "Has Barcode"},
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
            candidates, events = await query_erp_product("Test")
            assert len(candidates) == 1
            assert candidates[0].barcode == "8690504008699"


@pytest.mark.asyncio
async def test_erp_unsupported_mode():
    with patch("app.erp.client.settings") as s:
        s.erp_mode = "weird_mode"
        candidates, events = await query_erp_product("ANY")
        assert events[0].status == "error"
        assert "Unsupported" in events[0].detail
