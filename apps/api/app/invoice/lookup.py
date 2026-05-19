from app.invoice.parser import parse_ubl_invoice, ParsedInvoice, InvoiceLine
from app.pipeline.online_lookup import lookup_with_mode
from app.config import settings
from app.schemas import LookupResponse


async def lookup_invoice_barcodes(
    xml_bytes: bytes, mode: str | None = None, query_word: str | None = None
) -> dict:
    """Parse an e-invoice XML and look up barcodes for each product line."""
    parsed = parse_ubl_invoice(xml_bytes)
    lookup_mode = (mode or settings.default_mode or "rule_based").lower()
    qw = (query_word or settings.query_word).strip()

    results = []
    for line in parsed.lines:
        if not line.product_name:
            continue

        # If barcode already exists in the invoice, note it but still look up to enrich
        existing_barcode = line.barcode or line.standard_id

        # Run barcode lookup
        lookup_result = await lookup_with_mode(line.product_name.strip(), qw, lookup_mode)

        results.append({
            "line_number": line.line_number,
            "product_name": line.product_name,
            "quantity": line.quantity,
            "unit_price": line.unit_price,
            "line_total": line.line_total,
            "existing_barcode": existing_barcode,
            "existing_seller_id": line.seller_id,
            "found_barcode": lookup_result.barcode,
            "found_confidence": lookup_result.confidence,
            "found_status": lookup_result.status,
            "found_source": lookup_result.source,
            "candidates": [c.model_dump() for c in lookup_result.candidates[:3]],
            "pipeline": [p.model_dump() for p in lookup_result.pipeline],
            "raw_model_output": lookup_result.raw_model_output,
        })

    return {
        "invoice": {
            "invoice_id": parsed.metadata.invoice_id,
            "uuid": parsed.metadata.uuid,
            "issue_date": parsed.metadata.issue_date,
            "issue_time": parsed.metadata.issue_time,
            "supplier_name": parsed.metadata.supplier_name,
            "supplier_vkn": parsed.metadata.supplier_vkn,
            "customer_name": parsed.metadata.customer_name,
            "customer_vkn": parsed.metadata.customer_vkn,
            "currency": parsed.metadata.currency,
            "total_amount": parsed.metadata.total_amount,
            "tax_total": parsed.metadata.tax_total,
        },
        "lines": results,
        "mode_used": lookup_mode,
        "query_word_used": qw,
        "summary": {
            "total_lines": len(parsed.lines),
            "lines_with_existing_barcode": sum(1 for r in results if r["existing_barcode"]),
            "lines_with_found_barcode": sum(1 for r in results if r["found_barcode"]),
            "lines_matched": sum(1 for r in results if r["found_status"] == "matched"),
            "lines_not_found": sum(1 for r in results if r["found_status"] == "not_found"),
            "lines_error": sum(1 for r in results if r["found_status"] == "error"),
        },
    }
