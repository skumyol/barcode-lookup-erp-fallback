"""Mock confirmation endpoints for sending selected barcode results to a remote server."""

import logging
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/confirm", tags=["confirm"])
logger = logging.getLogger(__name__)


class LookupConfirmRequest(BaseModel):
    product_name: str
    selected_barcode: str | None
    mode_used: str
    query_word: str | None = None
    confidence: float | None = None


class InvoiceLineSelection(BaseModel):
    line_number: int
    product_name: str
    selected_barcode: str | None
    existing_barcode: str | None = None
    quantity: str | None = None
    unit_price: str | None = None


class InvoiceConfirmRequest(BaseModel):
    invoice_id: str | None = None
    supplier_name: str | None = None
    customer_name: str | None = None
    selections: list[InvoiceLineSelection]
    mode_used: str
    query_word_used: str | None = None


class ConfirmResponse(BaseModel):
    ok: bool
    message: str
    sent_at: str
    remote_status: str


@router.post("/lookup")
async def confirm_lookup(payload: LookupConfirmRequest) -> ConfirmResponse:
    """Mock: send a single confirmed barcode selection to a remote ERP server."""
    import datetime

    sent_at = datetime.datetime.now(datetime.timezone.utc).isoformat()
    logger.info(
        "[MOCK] Sending confirmed lookup to remote server: product=%s barcode=%s mode=%s",
        payload.product_name,
        payload.selected_barcode,
        payload.mode_used,
    )

    return ConfirmResponse(
        ok=True,
        message=f"'{payload.product_name}' için barkod '{payload.selected_barcode or 'YOK'}' uzak sunucuya gönderildi (mock).",
        sent_at=sent_at,
        remote_status="mock_accepted",
    )


@router.post("/invoice")
async def confirm_invoice(payload: InvoiceConfirmRequest) -> ConfirmResponse:
    """Mock: send confirmed invoice barcode selections to a remote ERP server."""
    import datetime

    sent_at = datetime.datetime.now(datetime.timezone.utc).isoformat()
    matched = sum(1 for s in payload.selections if s.selected_barcode)
    logger.info(
        "[MOCK] Sending confirmed invoice to remote server: invoice=%s lines=%d matched=%d",
        payload.invoice_id,
        len(payload.selections),
        matched,
    )

    return ConfirmResponse(
        ok=True,
        message=f"Fatura '{payload.invoice_id or 'BİLİNMİYOR'}' için {len(payload.selections)} satırdan {matched} eşleşme uzak sunucuya gönderildi (mock).",
        sent_at=sent_at,
        remote_status="mock_accepted",
    )
