from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import ValidationError
from app.schemas import LookupRequest, LookupResponse, CompareRequest, CompareResponse
from app.pipeline.online_lookup import lookup_with_mode
from app.pipeline.compare import run_compare
from app.config import settings
from app.utils.xml_handler import parse_request, model_to_xml

router = APIRouter()


def _wants_xml(request: Request) -> bool:
    accept = request.headers.get("accept", "").lower()
    return "application/xml" in accept or "text/xml" in accept


@router.post("/lookup", response_model=LookupResponse)
async def lookup(request: Request):
    try:
        req = await parse_request(request, LookupRequest)
        mode = (req.mode or settings.default_mode or "rule_based").lower()
        result = await lookup_with_mode(req.product_name.strip(), req.query_word, mode)
        if _wants_xml(request):
            return Response(content=model_to_xml(result, "LookupResponse"), media_type="application/xml")
        return result
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))


@router.post("/compare", response_model=CompareResponse)
async def compare(request: Request):
    req = await parse_request(request, CompareRequest)
    result = await run_compare(req.product_name.strip(), req.query_word, req.modes)
    if _wants_xml(request):
        return Response(content=model_to_xml(result, "CompareResponse"), media_type="application/xml")
    return result
