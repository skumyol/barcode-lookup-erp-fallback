import re
from rapidfuzz import fuzz

BARCODE_RE = re.compile(r"(?<!\d)(\d{8}|\d{12}|\d{13}|\d{14})(?!\d)")


def normalize_text(value: str) -> str:
    return " ".join(
        value.upper()
        .replace("İ", "I").replace("Ş", "S").replace("Ğ", "G")
        .replace("Ü", "U").replace("Ö", "O").replace("Ç", "C")
        .replace(".", " ").replace("-", " ").replace("_", " ")
        .split()
    )


def extract_barcodes(text: str) -> list[str]:
    if not text:
        return []
    return list(dict.fromkeys(BARCODE_RE.findall(text)))


def classify_barcode(code: str) -> str | None:
    length = len(code)
    if length == 8:
        return "EAN8"
    if length == 12:
        return "UPC_A"
    if length == 13:
        return "EAN13"
    if length == 14:
        return "GTIN14"
    return None


def is_valid_ean13(code: str) -> bool:
    if not re.fullmatch(r"\d{13}", code):
        return False
    digits = [int(c) for c in code]
    check = (10 - ((sum(digits[0:12:2]) + 3 * sum(digits[1:12:2])) % 10)) % 10
    return check == digits[-1]


def normalize_product_name(value: str) -> str:
    return normalize_text(value)


def parse_product_features(product_name: str) -> dict:
    return {}


def score_candidate(
    barcode: str,
    product_name: str,
    title: str | None,
    snippet: str | None,
    rank: int,
    barcode_type: str | None = None,
    valid_checksum: bool | None = None,
    occurrence_count: int = 1,
) -> tuple[float, dict]:
    text = normalize_text(f"{title or ''} {snippet or ''}")
    product = normalize_product_name(product_name)

    name_similarity = fuzz.partial_ratio(product, text) / 100 if text else 0.0

    if valid_checksum is None:
        valid_checksum = is_valid_ean13(barcode)
    barcode_validity = 1.0 if valid_checksum else 0.3

    result_rank = max(0.0, 1.0 - (rank * 0.1))

    barkod_keyword_presence = 1.0 if ("BARKOD" in text or "BARKODU" in text) else 0.0

    size_pack_match = 0.0
    source_quality = 0.8
    occurrence_bonus = min(1.0, occurrence_count * 0.33)

    breakdown = {
        "name_similarity": round(name_similarity, 4),
        "barcode_validity": round(barcode_validity, 4),
        "result_rank": round(result_rank, 4),
        "barkod_keyword_presence": round(barkod_keyword_presence, 4),
        "size_pack_match": round(size_pack_match, 4),
        "source_quality": round(source_quality, 4),
        "occurrence_count": round(occurrence_bonus, 4),
    }

    final_score = round(
        min(
            1.0,
            0.30 * name_similarity
            + 0.15 * barcode_validity
            + 0.15 * result_rank
            + 0.10 * barkod_keyword_presence
            + 0.15 * size_pack_match
            + 0.10 * source_quality
            + 0.05 * occurrence_bonus,
        ),
        4,
    )

    return final_score, breakdown
