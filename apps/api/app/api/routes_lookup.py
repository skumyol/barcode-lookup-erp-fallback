from fastapi import APIRouter, HTTPException
from app.schemas import LookupRequest, LookupResponse, CompareRequest, CompareResponse
from app.pipeline.online_lookup import lookup_with_mode
from app.pipeline.compare import run_compare
from app.config import settings

router = APIRouter()


@router.post("/lookup", response_model=LookupResponse)
async def lookup(req: LookupRequest):
    try:
        mode = (req.mode or settings.default_mode or "rule_based").lower()
        return await lookup_with_mode(req.product_name.strip(), req.query_word, mode)
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))


@router.post("/compare", response_model=CompareResponse)
async def compare(req: CompareRequest):
    return await run_compare(req.product_name.strip(), req.query_word, req.modes)
