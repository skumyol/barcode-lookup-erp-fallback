from pydantic import BaseModel, Field


class LookupRequest(BaseModel):
    product_name: str = Field(..., min_length=2)
    query_word: str | None = None
    mode: str | None = None


class CompareRequest(BaseModel):
    product_name: str = Field(..., min_length=2)
    query_word: str | None = None
    modes: list[str] = Field(default_factory=lambda: ["rule_based"])


class PipelineEvent(BaseModel):
    stage: str
    status: str
    detail: str | None = None
    score: float | None = None
    latency_ms: int | None = None


class SearchResult(BaseModel):
    rank: int
    title: str | None = None
    url: str | None = None
    snippet: str | None = None
    provider: str


class BarcodeCandidate(BaseModel):
    barcode: str
    barcode_type: str | None = None
    valid_checksum: bool | None = None
    score: float
    score_breakdown: dict | None = None
    source: str = "online_search"
    source_title: str | None = None
    source_url: str | None = None
    snippet: str | None = None
    product_name: str | None = None
    erp_code: str | None = None
    supplier_code: str | None = None


class LookupResponse(BaseModel):
    mode: str
    product_name: str
    query: str | None = None
    barcode: str | None
    confidence: float
    candidates: list[BarcodeCandidate]
    status: str
    source: str
    pipeline: list[PipelineEvent]
    notes: str | None = None
    raw_model_output: dict | None = None


class CompareResponse(BaseModel):
    product_name: str
    query: str | None = None
    results: list[LookupResponse]


# Debug endpoint request models

class SearchTestRequest(BaseModel):
    query: str = Field(..., min_length=1)
    provider: str | None = None
    max_results: int = 10


class ExtractBarcodesRequest(BaseModel):
    text: str


class ScoreCandidateInput(BaseModel):
    title: str | None = None
    url: str | None = None
    snippet: str | None = None


class ScoreCandidatesRequest(BaseModel):
    product_name: str
    search_results: list[ScoreCandidateInput]
