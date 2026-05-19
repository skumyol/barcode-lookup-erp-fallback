import xml.etree.ElementTree as ET
from dataclasses import dataclass


NS = {
    "cac": "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2",
    "cbc": "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2",
}


@dataclass
class InvoiceLine:
    line_number: int
    product_name: str
    quantity: str | None
    unit_price: str | None
    line_total: str | None
    barcode: str | None
    seller_id: str | None
    standard_id: str | None


@dataclass
class InvoiceMetadata:
    invoice_id: str | None
    uuid: str | None
    issue_date: str | None
    issue_time: str | None
    supplier_name: str | None
    supplier_vkn: str | None
    customer_name: str | None
    customer_vkn: str | None
    currency: str | None
    total_amount: str | None
    tax_total: str | None


@dataclass
class ParsedInvoice:
    metadata: InvoiceMetadata
    lines: list[InvoiceLine]


def _text(element: ET.Element | None, tag: str, ns: dict = NS) -> str | None:
    """Safely get text from an element."""
    if element is None:
        return None
    child = element.find(tag, ns)
    return child.text if child is not None else None


def parse_ubl_invoice(xml_bytes: bytes) -> ParsedInvoice:
    """Parse a Turkish UBL e-invoice XML and extract metadata + product lines."""
    root = ET.fromstring(xml_bytes)

    # Metadata
    metadata = InvoiceMetadata(
        invoice_id=_text(root, ".//cbc:ID"),
        uuid=_text(root, ".//cbc:UUID"),
        issue_date=_text(root, ".//cbc:IssueDate"),
        issue_time=_text(root, ".//cbc:IssueTime"),
        supplier_name=_text(root, ".//cac:AccountingSupplierParty/cac:Party/cac:PartyName/cbc:Name"),
        supplier_vkn=_text(root, ".//cac:AccountingSupplierParty/cac:Party/cbc:EndpointID"),
        customer_name=_text(root, ".//cac:AccountingCustomerParty/cac:Party/cac:PartyName/cbc:Name"),
        customer_vkn=_text(root, ".//cac:AccountingCustomerParty/cac:Party/cbc:EndpointID"),
        currency=_text(root, ".//cbc:DocumentCurrencyCode"),
        total_amount=_text(root, ".//cac:LegalMonetaryTotal/cbc:TaxInclusiveAmount"),
        tax_total=_text(root, ".//cac:TaxTotal/cbc:TaxAmount"),
    )

    # Invoice lines
    lines: list[InvoiceLine] = []
    for i, line in enumerate(root.findall(".//cac:InvoiceLine", NS), start=1):
        item = line.find("cac:Item", NS)
        lines.append(
            InvoiceLine(
                line_number=i,
                product_name=_text(item, "cbc:Name") if item is not None else None,
                quantity=_text(line, "cbc:InvoicedQuantity"),
                unit_price=_text(line, "cac:Price/cbc:PriceAmount"),
                line_total=_text(line, "cbc:LineExtensionAmount"),
                barcode=_text(item, "cac:BuyersItemIdentification/cbc:ID") if item is not None else None,
                seller_id=_text(item, "cac:SellersItemIdentification/cbc:ID") if item is not None else None,
                standard_id=_text(item, "cac:StandardItemIdentification/cbc:ID") if item is not None else None,
            )
        )

    return ParsedInvoice(metadata=metadata, lines=lines)
