from fastapi import APIRouter, HTTPException, Request, Response, UploadFile, File, Form
from app.invoice.lookup import lookup_invoice_barcodes
from app.utils.xml_handler import model_to_xml

router = APIRouter()


def _wants_xml(request: Request) -> bool:
    accept = request.headers.get("accept", "").lower()
    return "application/xml" in accept or "text/xml" in accept


@router.post("/invoice/lookup")
async def invoice_lookup(
    request: Request,
    file: UploadFile = File(...),
    mode: str | None = Form(None),
    query_word: str | None = Form(None),
):
    """Upload a UBL e-invoice XML file and look up barcodes for each product line."""
    try:
        xml_bytes = await file.read()
        result = await lookup_invoice_barcodes(xml_bytes, mode=mode, query_word=query_word)

        if _wants_xml(request):
            return Response(
                content=model_to_xml(_dict_to_model(result), "InvoiceLookupResponse"),
                media_type="application/xml",
            )
        return result
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Invoice processing error: {e}")


class _FakeModel:
    """Minimal wrapper so model_to_xml can serialize plain dicts."""

    def __init__(self, data: dict):
        self._data = data

    def model_dump(self) -> dict:
        return self._data


def _dict_to_model(data: dict) -> _FakeModel:
    return _FakeModel(data)
