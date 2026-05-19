from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes_health import router as health_router
from app.api.routes_lookup import router as lookup_router
from app.api.routes_debug import router as debug_router
from app.api.routes_invoice import router as invoice_router
from app.api.routes_confirm import router as confirm_router
from app.config import settings

app = FastAPI(title="Barcode Lookup API")

_origins = [o.strip() for o in settings.cors_origins.split(",")] if settings.cors_origins != "*" else ["*"]
app.add_middleware(CORSMiddleware, allow_origins=_origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

app.include_router(health_router)
app.include_router(lookup_router)
app.include_router(debug_router)
app.include_router(invoice_router)
app.include_router(confirm_router)
