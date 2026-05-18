from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import settings
from app.schemas import BarcodeCandidate, PipelineEvent


async def query_erp_product(product_name: str) -> tuple[list[BarcodeCandidate], list[PipelineEvent]]:
    mode = settings.erp_mode.lower().strip()

    if mode == "mock":
        return [], [
            PipelineEvent(
                stage="erp_lookup",
                status="not_found",
                detail="ERP mock is enabled and intentionally always returns not found for demo.",
            )
        ]

    if mode == "sql":
        if not settings.erp_database_url:
            return [], [PipelineEvent(stage="erp_lookup", status="error", detail="ERP_DATABASE_URL is missing.")]
        if not settings.erp_sql_query:
            return [], [PipelineEvent(stage="erp_lookup", status="error", detail="ERP_SQL_QUERY is missing.")]

        engine = create_async_engine(settings.erp_database_url, pool_pre_ping=True)
        async with engine.connect() as conn:
            result = await conn.execute(text(settings.erp_sql_query), {"product_name": product_name})
            rows = result.mappings().all()
        await engine.dispose()

        candidates: list[BarcodeCandidate] = []
        for row in rows:
            row_dict = dict(row)
            barcode = row_dict.get("barcode")
            if not barcode:
                continue
            candidates.append(
                BarcodeCandidate(
                    barcode=str(barcode),
                    score=float(row_dict.get("score") or 1.0),
                    source="erp_sql",
                    product_name=row_dict.get("product_name"),
                    erp_code=row_dict.get("erp_code"),
                    supplier_code=row_dict.get("supplier_code"),
                    source_title=row_dict.get("product_name"),
                    snippet="Matched from ERP SQL query.",
                )
            )

        if candidates:
            return candidates, [PipelineEvent(stage="erp_lookup", status="found", detail=f"ERP SQL returned {len(candidates)} candidate(s).", score=candidates[0].score)]

        return [], [PipelineEvent(stage="erp_lookup", status="not_found", detail="ERP SQL returned no product rows.")]

    return [], [PipelineEvent(stage="erp_lookup", status="error", detail=f"Unsupported ERP_MODE: {settings.erp_mode}")]
