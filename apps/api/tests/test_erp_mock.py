import pytest
from app.erp.client import query_erp_product


@pytest.mark.asyncio
async def test_mock_erp_returns_not_found():
    candidates, events = await query_erp_product("ANY PRODUCT")
    assert candidates == []
    assert events[0].status == "not_found"
